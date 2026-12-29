import pytest
from datetime import timedelta
from app.services.attack_chain import CHAIN_WINDOW, AttackChainService
from app.models.event import Event

def test_chain_window_defined():
    assert CHAIN_WINDOW == timedelta(minutes=120)

def test_module_import():
    # Test that the attack chain service module can be imported without errors
    service = AttackChainService()
    assert service.time_window == timedelta(minutes=120)

def test_generate_chain_summary():
    service = AttackChainService()
    
    # Test empty
    assert service._generate_chain_summary([]) == "Empty attack chain."
    
    # Test Account Takeover -> Fraud
    events = [
        Event(event_type="AUTHENTICATION"),
        Event(event_type="TRANSACTION")
    ]
    assert service._generate_chain_summary(events) == "Potential Account Takeover leading to Financial Fraud."
    
    # Test generic
    events = [
        Event(event_type="OTHER"),
        Event(event_type="UNKNOWN")
    ]
    summary = service._generate_chain_summary(events)
    assert "Suspicious sequence of 2 events" in summary
