from __future__ import annotations

from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, JSON, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class AttackChain(Base):
    __tablename__ = "attack_chains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chain_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    severity: Mapped[Optional[str]] = mapped_column(String(20))
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    detected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    entity_ids: Mapped[List[int]] = mapped_column(JSON, default=list)
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata", JSON, default=dict)

    events: Mapped[List["AttackChainEvent"]] = relationship(
        "AttackChainEvent", back_populates="attack_chain", cascade="all, delete-orphan"
    )

class AttackChainEvent(Base):
    __tablename__ = "attack_chain_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attack_chain_id: Mapped[int] = mapped_column(Integer, ForeignKey("attack_chains.id"))
    event_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    contribution_score: Mapped[float] = mapped_column(Float, default=0.0)

    attack_chain: Mapped["AttackChain"] = relationship("AttackChain", back_populates="events")
