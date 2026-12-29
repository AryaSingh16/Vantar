import logging
from typing import List
from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.event import Event
from app.models.entity import Entity

logger = logging.getLogger(__name__)

class TemporalCorrelationService:
    @staticmethod
    async def get_recent_events_for_entity(session: AsyncSession, entity: Entity, window_minutes: int = 60) -> List[Event]:
        """
        Fetch events involving this entity within the last `window_minutes`.
        """
        cutoff_time = entity.last_seen - timedelta(minutes=window_minutes)
        
        # Depending on entity type, we check the corresponding field in Event
        field_map = {
            "USER": Event.user_id,
            "DEVICE": Event.device_id,
            "ACCOUNT": Event.account_id,
            "SESSION": Event.session_id,
            "IP_ADDRESS": Event.ip_address,
        }
        
        event_field = field_map.get(entity.entity_type)
        if not event_field:
            return []

        stmt = select(Event).where(
            event_field == entity.entity_value,
            Event.timestamp >= cutoff_time
        ).order_by(Event.timestamp.asc())
        
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def correlate_events(cls, session: AsyncSession, event: Event):
        """
        Main entry point for temporal correlation. We can analyze velocity,
        impossible travel, or specific attack chains (e.g., auth failure -> success -> transfer).
        """
        # We would run this for the user_id or account_id associated with the event
        if not event.user_id:
            return
            
        # Example: Just a placeholder for velocity check
        # In a real scenario, this is where we'd feed recent events into a rules engine
        # or generate features for the ML model.
        pass

temporal_correlation_service = TemporalCorrelationService()
