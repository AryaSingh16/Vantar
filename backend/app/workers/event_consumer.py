import asyncio
import json
import logging
import time
import uuid as uuid_module
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from sqlalchemy import select as sa_select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.database import engine
from app.models.event import Event
from app.models.alert import Alert
from app.services.entity_resolution import entity_resolution_service
from app.services.temporal_correlation import temporal_correlation_service
from app.services.risk_engine import risk_engine_service
from app.services.attack_chain import attack_chain_service
from app.metrics import (
    record_event_ingested,
    record_scoring_latency,
    record_alert_generated,
    record_dlq_event,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vantar.worker")

EVENT_COLUMNS = {
    "event_id", "timestamp", "event_type", "source", "schema_version",
    "user_id", "device_id", "account_id", "session_id", "ip_address",
    "geo_latitude", "geo_longitude", "geo_country", "geo_city",
    "risk_signal", "severity", "details", "metadata_",
    "is_attack", "attack_scenario_id"
}

DLQ_TOPIC = "vantar.events.dlq"
MAX_RETRIES = 3
BACKOFF_BASE_SECONDS = 0.5

async def send_to_dlq(producer: AIOKafkaProducer, raw_payload: dict, error_message: str):
    """Route poison-pill / unprocessable events to Dead-Letter Queue."""
    dlq_record = {
        "failed_at": datetime.now(timezone.utc).isoformat(),
        "error": error_message,
        "original_payload": raw_payload,
    }
    try:
        await producer.send_and_wait(DLQ_TOPIC, json.dumps(dlq_record).encode("utf-8"))
        record_dlq_event(reason=error_message[:50])
        logger.warning(f"Event routed to DLQ topic {DLQ_TOPIC}: {error_message}")
    except Exception as e:
        logger.error(f"Failed to publish to DLQ topic {DLQ_TOPIC}: {e}")

async def process_single_event(session: AsyncSession, event_data: dict) -> None:
    """Processes a single event transactionally with idempotency protection."""
    eid = event_data.get("event_id")

    # Idempotency check: duplicate event_id
    existing_check = await session.execute(
        sa_select(Event.id).where(Event.event_id == eid)
    )
    if existing_check.scalar_one_or_none() is not None:
        logger.info(f"Duplicate event {eid} safely ignored (idempotent)")
        return

    new_event = Event(**event_data)
    session.add(new_event)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        logger.info(f"Integrity conflict on event {eid}; treated as idempotent duplicate")
        return

    await session.refresh(new_event)

    # Entity Resolution & Temporal Correlation
    entities = await entity_resolution_service.process_event(session, new_event)

    recent_events = []
    primary_entity = next((e for e in entities if e.entity_type == "USER"), None)
    if primary_entity:
        recent_events = await temporal_correlation_service.get_recent_events_for_entity(
            session, primary_entity
        )

    # Risk Engine & Scoring Latency Measurement
    start_time = time.perf_counter()
    fusion_score = await risk_engine_service.evaluate_event(
        session, new_event, entities, recent_events
    )
    duration = time.perf_counter() - start_time
    record_scoring_latency(duration)

    # Attack Chain Correlation
    chain = await attack_chain_service.process_event(
        session, new_event, entities, fusion_score or 0.0
    )

    # Alert Generation
    if chain and (fusion_score or 0.0) >= 0.3:
        existing = await session.execute(
            sa_select(Alert).where(Alert.attack_chain_id == chain.id)
        )
        if not existing.scalars().first():
            sev = chain.severity or "MEDIUM"
            alert = Alert(
                alert_id=str(uuid_module.uuid4()),
                attack_chain_id=chain.id,
                severity=sev,
                status="NEW",
                title=chain.summary or "Suspicious activity detected",
                description=f"Fusion risk score: {fusion_score:.2f}",
                entity_ids=chain.entity_ids or [],
                risk_score=fusion_score or 0.0,
                event_count=1,
            )
            session.add(alert)
            record_alert_generated(severity=sev)

    await session.commit()
    record_event_ingested(event_type=event_data.get("event_type", "UNKNOWN"), status="processed")

async def consume_events():
    settings = get_settings()
    topics = ["vantar.events.normalized"]

    consumer = AIOKafkaConsumer(
        *topics,
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="vantar-event-worker",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )

    producer = AIOKafkaProducer(
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
    )

    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    connected = False
    for i in range(10):
        try:
            await consumer.start()
            await producer.start()
            connected = True
            break
        except Exception as e:
            logger.warning(f"Kafka broker/topics not ready, retrying in 3s... ({e})")
            await asyncio.sleep(3)

    if not connected:
        logger.error("Failed to connect to Kafka after 10 retries.")
        return

    logger.info(f"Vantar worker active. Consuming from {topics}, DLQ enabled on {DLQ_TOPIC}")

    try:
        async for msg in consumer:
            raw_data = dict(msg.value)
            event_data = dict(raw_data)

            if "metadata" in event_data:
                event_data["metadata_"] = event_data.pop("metadata")

            if isinstance(event_data.get("timestamp"), str):
                event_data["timestamp"] = datetime.fromisoformat(
                    event_data["timestamp"].replace("Z", "+00:00")
                )

            event_data = {k: v for k, v in event_data.items() if k in EVENT_COLUMNS}
            eid = event_data.get("event_id", "unknown")

            # Retries with exponential backoff & DLQ routing
            success = False
            last_err = None

            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    async with async_session() as session:
                        await process_single_event(session, event_data)
                    success = True
                    break
                except Exception as e:
                    last_err = e
                    backoff = BACKOFF_BASE_SECONDS * (2 ** (attempt - 1))
                    logger.warning(
                        f"Attempt {attempt}/{MAX_RETRIES} failed for event {eid}: {e}. Retrying in {backoff}s..."
                    )
                    await asyncio.sleep(backoff)

            if not success:
                logger.error(f"Event {eid} permanently failed after {MAX_RETRIES} attempts. Routing to DLQ.")
                await send_to_dlq(producer, raw_data, str(last_err))

    finally:
        await consumer.stop()
        await producer.stop()

if __name__ == "__main__":
    asyncio.run(consume_events())
