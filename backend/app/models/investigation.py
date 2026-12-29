from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base

class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[str] = mapped_column(String(36), unique=True)
    alert_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("alerts.id"))
    status: Mapped[str] = mapped_column(String(30), default="OPEN")
    analyst_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"))
    severity: Mapped[Optional[str]] = mapped_column(String(20))
    title: Mapped[Optional[str]] = mapped_column(String(500))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    verdict: Mapped[Optional[str]] = mapped_column(String(30))
    verdict_reason: Mapped[Optional[str]] = mapped_column(Text)


class InvestigationEvent(Base):
    __tablename__ = "investigation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("investigations.id"))
    event_id: Mapped[Optional[str]] = mapped_column(String(36))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    added_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"))


class AnalystDecision(Base):
    __tablename__ = "analyst_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    decision_id: Mapped[str] = mapped_column(String(36), unique=True)
    investigation_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("investigations.id"))
    analyst_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    decision: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata", JSON, default=dict)

class AgentInsight(Base):
    __tablename__ = "agent_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[int] = mapped_column(Integer, ForeignKey("investigations.id"))
    agent_type: Mapped[str] = mapped_column(String(50)) # 'CYBER_TRACER', 'FINANCIAL_TRACER'
    content: Mapped[str] = mapped_column(Text)
    evidence: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
