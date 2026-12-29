from __future__ import annotations

from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class Entity(Base):
    __tablename__ = "entities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_value: Mapped[str] = mapped_column(String(255), nullable=False)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata", JSON, default=dict)

    relationships_as_source: Mapped[List["EntityRelationship"]] = relationship(
        "EntityRelationship",
        foreign_keys="[EntityRelationship.source_entity_id]",
        back_populates="source_entity"
    )
    relationships_as_target: Mapped[List["EntityRelationship"]] = relationship(
        "EntityRelationship",
        foreign_keys="[EntityRelationship.target_entity_id]",
        back_populates="target_entity"
    )

    __table_args__ = (
        UniqueConstraint('entity_type', 'entity_value', name='uq_entity_type_value'),
    )


class EntityRelationship(Base):
    __tablename__ = "entity_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_entity_id: Mapped[int] = mapped_column(Integer, ForeignKey("entities.id"))
    target_entity_id: Mapped[int] = mapped_column(Integer, ForeignKey("entities.id"))
    relationship_type: Mapped[str] = mapped_column(String(50))
    first_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    strength: Mapped[float] = mapped_column(Float, default=1.0)
    event_count: Mapped[int] = mapped_column(Integer, default=1)

    source_entity: Mapped["Entity"] = relationship("Entity", foreign_keys=[source_entity_id], back_populates="relationships_as_source")
    target_entity: Mapped["Entity"] = relationship("Entity", foreign_keys=[target_entity_id], back_populates="relationships_as_target")

    __table_args__ = (
        UniqueConstraint('source_entity_id', 'target_entity_id', 'relationship_type', name='uq_entity_relationship'),
    )
