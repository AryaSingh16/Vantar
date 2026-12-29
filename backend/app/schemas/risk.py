from __future__ import annotations

from typing import Optional, List
from datetime import datetime
from pydantic import Field

from app.schemas.common import FusionBaseModel, RiskLevel, EntityType

class RiskContributor(FusionBaseModel):
    signal_name: str
    contribution: float
    description: str

class RiskScoreResponse(FusionBaseModel):
    entity_id: int
    entity_type: EntityType
    risk_level: RiskLevel
    cyber_score: float
    identity_score: float
    transaction_score: float
    temporal_score: float
    fusion_score: float
    contributors: List[RiskContributor] = Field(default_factory=list)
    calculated_at: datetime

class RiskHistory(FusionBaseModel):
    entity_id: int
    scores: List[RiskScoreResponse] = Field(default_factory=list)
