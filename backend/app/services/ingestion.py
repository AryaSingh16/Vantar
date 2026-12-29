import logging
from typing import Dict, Any, Tuple
from app.schemas.events import NormalizedEvent
from app.services.kafka_producer import producer_service
from app.schemas.common import EventType

logger = logging.getLogger(__name__)

class IngestionService:
    @staticmethod
    def _get_topic_for_event(event_type: EventType) -> str:
        # Map event types to specific Kafka topics
        topic_map = {
            EventType.AUTHENTICATION: "vantar.events.auth",
            EventType.DEVICE: "vantar.events.device",
            EventType.SESSION: "vantar.events.auth", # Group with auth
            EventType.ENDPOINT: "vantar.events.endpoint",
            EventType.NETWORK: "vantar.events.network",
            EventType.DNS: "vantar.events.network", # Group with network
            EventType.TRANSACTION: "vantar.events.transaction",
            EventType.BENEFICIARY: "vantar.events.account",
            EventType.ACCOUNT: "vantar.events.account",
            EventType.THREAT_INTEL: "vantar.events.threat",
            EventType.FRAUD_ALERT: "vantar.events.alert",
            EventType.ANALYST_DECISION: "vantar.events.alert", # Group with alerts
        }
        return topic_map.get(event_type, "vantar.events.normalized")

    @staticmethod
    async def process_event(event_data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validates and ingests an event.
        Returns (success, message).
        """
        try:
            # 1. Validation and Normalization
            event = NormalizedEvent(**event_data)
            
            # 2. Convert to dictionary for Kafka
            # Use model_dump(mode='json') to serialize datetimes properly
            event_dict = event.model_dump(mode='json')
            
            # 3. Determine target topic
            topic = IngestionService._get_topic_for_event(event.event_type)
            
            # 4. Send to Kafka
            success = await producer_service.send_event(topic, event_dict)
            
            if success:
                # Also send to a normalized firehose topic for the correlation engine
                await producer_service.send_event("vantar.events.normalized", event_dict)
                logger.info(f"[TRACE {event_dict['event_id']}] (b) pushed to Kafka topic {topic}")
                return True, f"Event {event.event_id} processed successfully"
            else:
                return False, "Failed to publish event to Kafka"
                
        except Exception as e:
            logger.error(f"Error processing event: {str(e)}")
            return False, f"Validation or processing error: {str(e)}"

ingestion_service = IngestionService()
