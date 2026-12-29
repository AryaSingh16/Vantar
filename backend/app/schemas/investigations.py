from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import Field

from app.schemas.common import FusionBaseModel, InvestigationStatus, Severity, DecisionVerdict

class InvestigationCreate(FusionBaseModel):
    alert_id: Optional[int] = None
    severity: Severity
    title: str
    notes: Optional[str] = None

class InvestigationUpdate(FusionBaseModel):
    status: Optional[InvestigationStatus] = None
    analyst_id: Optional[int] = None
    severity: Optional[Severity] = None
    title: Optional[str] = None
    notes: Optional[str] = None
    closed_at: Optional[datetime] = None
    verdict: Optional[DecisionVerdict] = None
    verdict_reason: Optional[str] = None

class InvestigationResponse(FusionBaseModel):
    id: int
    investigation_id: str
    alert_id: Optional[int] = None
    status: InvestigationStatus
    analyst_id: Optional[int] = None
    severity: Severity
    title: str
    notes: Optional[str] = None
    opened_at: datetime
    closed_at: Optional[datetime] = None
    verdict: Optional[DecisionVerdict] = None
    verdict_reason: Optional[str] = None

class DecisionCreate(FusionBaseModel):
    decision: DecisionVerdict
    reason: str
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict, alias="metadata_")

class DecisionResponse(FusionBaseModel):
    id: int
    decision_id: str
    investigation_id: int
    analyst_id: int
    decision: DecisionVerdict
    reason: str
    confidence: Optional[float] = None
    decided_at: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict, alias="metadata_")
