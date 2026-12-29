from fastapi import APIRouter, HTTPException, BackgroundTasks, status, Depends, Request
from typing import Dict, Any
import logging

from app.database import get_db
from app.services.ingestion import ingestion_service
from app.schemas.events import NormalizedEvent
from app.security.rbac import get_current_user, require_admin
from app.schemas.auth import TokenPayload

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_INGEST_BODY_BYTES = 1024 * 1024  # 1MB defense-in-depth ceiling

@router.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
async def ingest_event(
    request: Request,
    event: NormalizedEvent, 
    background_tasks: BackgroundTasks,
    current_user: TokenPayload = Depends(require_admin)
):
    """Ingest normalized security/financial event with strict Pydantic validation (extra=forbid) and body size limit."""
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_INGEST_BODY_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Payload size exceeds maximum allowed 1MB limit"
        )

    event_dict = event.model_dump(mode="json")
    eid = event.event_id

    async def process_in_background(event_data):
        success, message = await ingestion_service.process_event(event_data)
        if not success:
            logger.error(f"Background ingestion failed for event {eid}: {message}")

    logger.info(f"[TRACE {eid}] Ingestion request accepted and queued")
    background_tasks.add_task(process_in_background, event_dict)
    return {"status": "accepted", "message": "Event queued", "event_id": eid}

@router.get("/stats", response_model=Dict[str, int])
async def get_event_stats(
    db = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    from sqlalchemy import text
    r = await db.execute(text("""
        SELECT 
            COUNT(*) FILTER (WHERE event_type = 'NETWORK' AND details->>'is_encrypted' = 'false') as waf,
            COUNT(*) FILTER (WHERE event_type = 'AUTHENTICATION' AND details->>'success' = 'false') as auth_fail,
            COUNT(*) FILTER (WHERE event_type = 'ENDPOINT' AND severity = 'HIGH') as rbac
        FROM events
    """))
    row = r.fetchone()
    return {
        "waf_blocks": row[0] or 0,
        "auth_failures": row[1] or 0,
        "rbac_denials": row[2] or 0
    }
