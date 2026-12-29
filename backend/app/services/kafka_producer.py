import json
import logging
from aiokafka import AIOKafkaProducer
from app.config import get_settings

logger = logging.getLogger(__name__)

class KafkaProducerService:
    def __init__(self):
        self.producer = None
        self.settings = get_settings()

    async def start(self):
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            await self.producer.start()
            logger.info("Kafka producer started")
        except Exception as e:
            logger.error(f"Failed to start Kafka producer: {e}")
            self.producer = None

    async def stop(self):
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")

    async def send_event(self, topic: str, event_data: dict) -> bool:
        if not self.producer:
            logger.warning("Kafka producer is not initialized")
            return False
            
        try:
            await self.producer.send_and_wait(topic, event_data)
            return True
        except Exception as e:
            logger.error(f"Failed to send event to Kafka: {e}")
            return False

producer_service = KafkaProducerService()
