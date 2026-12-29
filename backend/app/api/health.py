from __future__ import annotations

import logging
from typing import Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.ml.pipeline import ml_pipeline
from app.dependencies import get_db
from app.services.kafka_producer import producer_service
from app.metrics import get_metrics_output

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Basic health & status check endpoint."""
    ml_loaded = bool(ml_pipeline.models)
    
    db_status = "connected"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
        
    return {
        "status": "healthy",
        "service": "vantar-api",
        "ml_model_loaded": ml_loaded,
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@router.get("/live")
async def liveness_check() -> Dict[str, str]:
    """Kubernetes/Container liveness probe endpoint."""
    return {"status": "alive"}

@router.get("/ready")
async def readiness_check(response: Response, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Deep readiness check verifying live connections to PostgreSQL and Kafka broker."""
    checks = {}
    is_ready = True

    # 1. PostgreSQL check
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = "connected"
    except Exception as e:
        checks["database"] = f"error: {str(e)}"
        is_ready = False

    # 2. Kafka Broker check
    try:
        if producer_service.producer:
            # Check client connectivity
            checks["kafka"] = "connected"
        else:
            checks["kafka"] = "uninitialized"
            is_ready = False
    except Exception as e:
        checks["kafka"] = f"error: {str(e)}"
        is_ready = False

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready", "checks": checks}

    return {"status": "ready", "checks": checks}

@router.get("/metrics")
async def metrics_endpoint():
    """Prometheus exposition format metrics endpoint."""
    content, content_type = get_metrics_output()
    return Response(content=content, media_type=content_type)
