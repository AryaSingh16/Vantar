import logging
from typing import Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.event import Event
from app.models.entity import Entity, EntityRelationship
from app.schemas.common import EntityType

logger = logging.getLogger(__name__)

class EntityResolutionService:
    @staticmethod
    async def get_or_create_entity(session: AsyncSession, entity_type: str, entity_value: str, event_time) -> Entity:
        stmt = select(Entity).where(
            Entity.entity_type == entity_type,
            Entity.entity_value == entity_value
        )
        result = await session.execute(stmt)
        entity = result.scalars().first()
        
        if entity:
            entity.last_seen = max(entity.last_seen, event_time)
            entity.event_count += 1
        else:
            entity = Entity(
                entity_type=entity_type,
                entity_value=entity_value,
                first_seen=event_time,
                last_seen=event_time,
                event_count=1
            )
            session.add(entity)
            await session.flush()  # to get the ID
            
        return entity

    @staticmethod
    async def get_or_create_relationship(session: AsyncSession, source_id: int, target_id: int, rel_type: str, event_time) -> EntityRelationship:
        stmt = select(EntityRelationship).where(
            EntityRelationship.source_entity_id == source_id,
            EntityRelationship.target_entity_id == target_id,
            EntityRelationship.relationship_type == rel_type
        )
        result = await session.execute(stmt)
        rel = result.scalars().first()
        
        if rel:
            rel.last_seen = max(rel.last_seen or event_time, event_time)
            rel.event_count += 1
        else:
            rel = EntityRelationship(
                source_entity_id=source_id,
                target_entity_id=target_id,
                relationship_type=rel_type,
                first_seen=event_time,
                last_seen=event_time,
                event_count=1
            )
            session.add(rel)
        return rel

    @classmethod
    async def process_event(cls, session: AsyncSession, event: Event):
        entities = []
        # Extract direct entities
        if event.user_id:
            entities.append(await cls.get_or_create_entity(session, EntityType.USER, event.user_id, event.timestamp))
        if event.device_id:
            entities.append(await cls.get_or_create_entity(session, EntityType.DEVICE, event.device_id, event.timestamp))
        if event.account_id:
            entities.append(await cls.get_or_create_entity(session, EntityType.ACCOUNT, event.account_id, event.timestamp))
        if event.session_id:
            entities.append(await cls.get_or_create_entity(session, EntityType.SESSION, event.session_id, event.timestamp))
        if event.ip_address:
            entities.append(await cls.get_or_create_entity(session, EntityType.IP_ADDRESS, event.ip_address, event.timestamp))
            
        # Create relationships between all extracted entities
        # Use a star topology centered around the primary entity
        primary_entity = next((e for e in entities if e.entity_type == EntityType.USER), None)
        if not primary_entity:
            primary_entity = next((e for e in entities if e.entity_type == EntityType.ACCOUNT), None)
        if not primary_entity and entities:
            primary_entity = entities[0]
        
        for e in entities:
            if primary_entity and e.id != primary_entity.id:
                rel_type = f"{primary_entity.entity_type}_CONNECTED_{e.entity_type}"
                await cls.get_or_create_relationship(
                    session, 
                    primary_entity.id, 
                    e.id, 
                    rel_type, 
                    event.timestamp
                )

        # Other specific relationships based on event_type could go here.
        
        return entities

entity_resolution_service = EntityResolutionService()
