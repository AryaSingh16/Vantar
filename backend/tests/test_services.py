import pytest
from app.models.event import Event

def test_risk_heuristics_cyber():
    from app.services.risk_engine import RiskEngineService
    from app.models.event import Event
    event = Event(event_type="NETWORK", details={"is_encrypted": False})
    score, contribs = RiskEngineService._evaluate_cyber_risk(event)
    assert score > 0.0
    assert any(c["signal_name"] == "unencrypted_traffic" for c in contribs)

def test_risk_heuristics_transaction():
    from app.services.risk_engine import RiskEngineService
    from app.models.event import Event
    event = Event(event_type="TRANSACTION", details={"amount": 50000, "is_new_beneficiary": True})
    score, contribs = RiskEngineService._evaluate_transaction_risk(event)
    assert score >= 0.6

def test_risk_heuristics_identity():
    from app.services.risk_engine import RiskEngineService
    from app.models.event import Event
    event = Event(event_type="AUTHENTICATION", details={"success": False})
    score, contribs = RiskEngineService._evaluate_identity_risk(event)
    assert score >= 0.2
