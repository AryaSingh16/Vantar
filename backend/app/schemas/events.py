from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
import uuid

from app.schemas.common import EventType, Severity, DecisionVerdict

class NormalizedEvent(BaseModel):
    model_config = {"extra": "forbid"}

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()), max_length=100)
    timestamp: datetime
    event_type: EventType
    source: str = Field(..., max_length=150)
    schema_version: str = Field("1.0", max_length=20)
    user_id: Optional[str] = Field(None, max_length=100, pattern=r"^[a-zA-Z0-9_-]*$")
    device_id: Optional[str] = Field(None, max_length=150, pattern=r"^[a-zA-Z0-9_.-]*$")
    account_id: Optional[str] = Field(None, max_length=100, pattern=r"^[a-zA-Z0-9_-]*$")
    session_id: Optional[str] = Field(None, max_length=255)
    ip_address: Optional[str] = Field(None, max_length=45) # IPv6 max len
    geo_latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    geo_longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    geo_country: Optional[str] = Field(None, max_length=10)
    geo_city: Optional[str] = Field(None, max_length=100)
    risk_signal: Optional[float] = Field(None, ge=0.0, le=1.0)
    severity: Optional[Severity] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    is_attack: Optional[bool] = None
    attack_scenario_id: Optional[str] = Field(None, max_length=100)

    @field_validator('timestamp')
    @classmethod
    def validate_timestamp(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v

class AuthenticationEventDetails(BaseModel):
    auth_method: str
    success: bool
    failure_reason: Optional[str] = None
    mfa_used: bool = False
    auth_source: Optional[str] = None

class DeviceEventDetails(BaseModel):
    device_type: str
    os: str
    browser: Optional[str] = None
    device_fingerprint: str
    is_new_device: bool = False
    is_known_device: bool = True

class SessionEventDetails(BaseModel):
    action: str  # created, expired, terminated
    duration_seconds: Optional[int] = None
    pages_visited: Optional[int] = None

class EndpointEventDetails(BaseModel):
    hostname: str
    process_name: str
    process_hash: Optional[str] = None
    parent_process: Optional[str] = None
    command_line: Optional[str] = None
    file_path: Optional[str] = None
    is_suspicious_process: bool = False

class NetworkEventDetails(BaseModel):
    protocol: str
    src_port: int
    dst_port: int
    dst_ip: str
    bytes_sent: int
    bytes_received: int
    is_encrypted: bool

class DNSEventDetails(BaseModel):
    query_domain: str
    query_type: str
    response_ip: Optional[str] = None
    is_dga_domain: bool = False
    threat_category: Optional[str] = None

class TransactionEventDetails(BaseModel):
    transaction_type: str  # wire, card, ach, internal
    amount: float
    currency: str
    merchant: Optional[str] = None
    merchant_category: Optional[str] = None
    beneficiary_id: Optional[str] = None
    beneficiary_name: Optional[str] = None
    is_international: bool = False
    is_new_beneficiary: bool = False
    channel: str

class BeneficiaryEventDetails(BaseModel):
    action: str  # created, modified, deleted
    beneficiary_name: str
    beneficiary_account: str
    beneficiary_bank: str
    beneficiary_country: str
    is_first_payment: bool = False

class AccountEventDetails(BaseModel):
    action: str  # password_change, email_change, etc.
    old_value_hash: Optional[str] = None
    new_value_hash: Optional[str] = None

class ThreatIntelEventDetails(BaseModel):
    indicator_type: str
    indicator_value: str
    threat_type: str
    confidence: float
    source_feed: str
    ttl_hours: int

class FraudAlertEventDetails(BaseModel):
    alert_source: str
    alert_type: str
    rule_id: str
    rule_name: str
    score: float
    description: str

class AnalystDecisionEventDetails(BaseModel):
    investigation_id: str
    decision: DecisionVerdict
    confidence: Optional[float] = None
    reasoning: str
    time_spent_seconds: Optional[int] = None
