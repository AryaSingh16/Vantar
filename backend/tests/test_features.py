import pytest
from app.ml.features import extract_features
from app.models.event import Event

def test_extract_features_network():
    event = {"event_type": "NETWORK", "details": {}}
    features = extract_features(event, [])
    assert features.get("c_is_network") == 1

def test_extract_features_transaction():
    event = {"event_type": "TRANSACTION", "details": {"amount": 500}}
    features = extract_features(event, [])
    assert features.get("f_is_tx") == 1
    assert features.get("f_amount") == 500

def test_extract_features_auth_failed():
    event = {"event_type": "AUTHENTICATION", "details": {"success": False}}
    features = extract_features(event, [])
    assert features.get("i_is_auth") == 1
    assert features.get("i_is_failed") == 1

def test_extract_features_history_velocity():
    event = {"event_type": "NETWORK", "timestamp": "2026-01-01T12:00:00Z", "details": {}}
    history = [
        {"event_type": "NETWORK", "timestamp": "2026-01-01T11:30:00Z"},
        {"event_type": "NETWORK", "timestamp": "2026-01-01T11:45:00Z"}
    ]
    features = extract_features(event, history)
    assert features.get("vel_events_1h") == 2

def test_extract_features_all_keys():
    event = {"event_type": "NETWORK", "details": {}}
    features = extract_features(event, [])
    # Just verify some basic keys are present
    expected_keys = [
        "c_is_network", "c_is_encrypted", "c_is_web_port", "c_flow_duration",
        "i_is_auth", "i_is_failed", "i_is_new_device",
        "f_is_tx", "f_amount", "f_is_transfer", "f_is_cashout",
        "vel_events_1h", "vel_auth_fails_1h", "cross_cyber_anomalies_1h"
    ]
    for key in expected_keys:
        assert key in features
