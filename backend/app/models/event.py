from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, Boolean, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base

class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(10), default="1.0")
    
    user_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    device_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    account_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    session_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True, index=True)
    geo_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    geo_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    geo_country: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    geo_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    risk_signal: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    
    is_attack: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    attack_scenario_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('ix_events_user_id_timestamp', 'user_id', 'timestamp'),
        Index('ix_events_account_id_timestamp', 'account_id', 'timestamp'),
        Index('ix_events_event_type_timestamp', 'event_type', 'timestamp'),
    )
