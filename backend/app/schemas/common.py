from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Any
import uuid

class EventType(str, Enum):
    AUTHENTICATION = "AUTHENTICATION"
    DEVICE = "DEVICE"
    SESSION = "SESSION"
    ENDPOINT = "ENDPOINT"
    NETWORK = "NETWORK"
    DNS = "DNS"
    TRANSACTION = "TRANSACTION"
    BENEFICIARY = "BENEFICIARY"
    ACCOUNT = "ACCOUNT"
    THREAT_INTEL = "THREAT_INTEL"
    FRAUD_ALERT = "FRAUD_ALERT"
    ANALYST_DECISION = "ANALYST_DECISION"

class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class RiskLevel(str, Enum):
    MINIMAL = "MINIMAL"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class InvestigationStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED"
    CLOSED_FRAUD = "CLOSED_FRAUD"
    CLOSED_LEGITIMATE = "CLOSED_LEGITIMATE"
    DISMISSED = "DISMISSED"

class UserRole(str, Enum):
    ADMIN = "ADMIN"
    ANALYST = "ANALYST"
    VIEWER = "VIEWER"

class AlertStatus(str, Enum):
    NEW = "NEW"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED_FRAUD = "RESOLVED_FRAUD"
    RESOLVED_LEGITIMATE = "RESOLVED_LEGITIMATE"
    FALSE_POSITIVE = "FALSE_POSITIVE"

class AttackChainStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CONFIRMED = "CONFIRMED"
    RESOLVED = "RESOLVED"
    FALSE_POSITIVE = "FALSE_POSITIVE"

class EntityType(str, Enum):
    USER = "USER"
    DEVICE = "DEVICE"
    IP_ADDRESS = "IP_ADDRESS"
    ACCOUNT = "ACCOUNT"
    SESSION = "SESSION"
    BENEFICIARY = "BENEFICIARY"
    ENDPOINT = "ENDPOINT"
    PROCESS = "PROCESS"

class DecisionVerdict(str, Enum):
    CONFIRMED_FRAUD = "CONFIRMED_FRAUD"
    LEGITIMATE = "LEGITIMATE"
    ESCALATE = "ESCALATE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"

# Pydantic Base
class FusionBaseModel(BaseModel):
    model_config = {"from_attributes": True}

class TimestampMixin(BaseModel):
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
    pages: int
