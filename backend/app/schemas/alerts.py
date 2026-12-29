from __future__ import annotations

from typing import Optional, List
from datetime import datetime
from pydantic import Field

from app.schemas.common import FusionBaseModel, TimestampMixin, Severity, AlertStatus

class AlertCreate(FusionBaseModel):
    attack_chain_id: Optional[int] = None
    severity: Severity
    title: str
    description: Optional[str] = None
    entity_ids: List[int] = Field(default_factory=list)
    risk_score: float = 0.0
    event_count: int = 0

class AlertUpdate(FusionBaseModel):
    status: Optional[AlertStatus] = None
    severity: Optional[Severity] = None
    title: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[int] = None
    resolved_at: Optional[datetime] = None

class AlertResponse(TimestampMixin, FusionBaseModel):
    id: int
    alert_id: str
    attack_chain_id: Optional[int] = None
    severity: Severity
    status: AlertStatus
    title: str
    description: Optional[str] = None
    entity_ids: List[int] = Field(default_factory=list)
    risk_score: float
    event_count: int
    assigned_to: Optional[int] = None
    resolved_at: Optional[datetime] = None
