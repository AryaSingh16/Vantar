import pytest
from fastapi.testclient import TestClient
import pandas as pd
from app.main import app
from app.ml.pipeline import FusionMLPipeline

client = TestClient(app)

def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "vantar-api"
    assert "ml_model_loaded" in data
    assert "timestamp" in data

def test_ml_feature_extraction():
    from app.ml.features import extract_features
    event = {
        "event_id": "test-1", "event_type": "AUTHENTICATION",
        "timestamp": "2026-01-01T12:00:00Z",
        "details": {"success": False, "mfa_used": False},
        "is_attack": True
    }
    features = extract_features(event, [])
    assert "i_is_auth" in features
    assert features["i_is_auth"] == 1
    assert features["i_is_failed"] == 1

def test_ml_inference():
    from app.ml.pipeline import FusionMLPipeline
    pipeline = FusionMLPipeline()
    event = {
        "event_id": "test-1", "event_type": "AUTHENTICATION",
        "timestamp": "2026-01-01T12:00:00Z",
        "details": {"success": False}, "is_attack": True
    }
    result = pipeline.predict(event, [])
    assert "status" in result
    assert "score" in result
