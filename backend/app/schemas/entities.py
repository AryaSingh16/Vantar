from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import Field

from app.schemas.common import FusionBaseModel, TimestampMixin, EntityType

class EntitySchema(FusionBaseModel):
    id: int
    entity_type: EntityType
    entity_value: str
    first_seen: datetime
    last_seen: datetime
    risk_score: float = 0.0
    event_count: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict, alias="metadata_")

class EntityRelationshipSchema(FusionBaseModel):
    id: int
    source_entity_id: int
    target_entity_id: int
    relationship_type: str
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    strength: float = 1.0
    event_count: int = 1

class EntityDetailResponse(EntitySchema):
    relationships_as_source: List[EntityRelationshipSchema] = []
    relationships_as_target: List[EntityRelationshipSchema] = []
    recent_events: List[Any] = []  # Can be expanded later
