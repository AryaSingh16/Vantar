from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base

class RiskScore(Base):
    __tablename__ = "risk_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("entities.id"))
    entity_type: Mapped[Optional[str]] = mapped_column(String(50))
    risk_level: Mapped[Optional[str]] = mapped_column(String(20))
    cyber_score: Mapped[float] = mapped_column(Float, default=0.0)
    identity_score: Mapped[float] = mapped_column(Float, default=0.0)
    transaction_score: Mapped[float] = mapped_column(Float, default=0.0)
    temporal_score: Mapped[float] = mapped_column(Float, default=0.0)
    fusion_score: Mapped[float] = mapped_column(Float, default=0.0)
    contributors: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    model_version_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("model_versions.id"))
