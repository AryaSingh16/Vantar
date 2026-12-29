from __future__ import annotations

from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.database import get_db
from app.models.audit import AuditLog
from app.security.rbac import get_current_user, require_analyst
from app.schemas.auth import TokenPayload
from app.services.audit import audit_service

router = APIRouter()

@router.get("/verify")
async def verify_audit_chain(
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(require_analyst)
) -> Dict[str, Any]:
    """Verify cryptographic integrity of the hash-chained audit log."""
    result = await audit_service.verify_chain(db)
    return result

@router.get("/logs")
async def get_audit_logs(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(require_analyst)
):
    """Retrieve chronologically ordered audit logs with hash chain metadata."""
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).offset(offset).limit(limit)
    res = await db.execute(stmt)
    logs = res.scalars().all()
    return [
        {
            "id": l.id,
            "audit_id": l.audit_id,
            "user_id": l.user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "timestamp": l.timestamp.isoformat() if l.timestamp else None,
            "ip_address": l.ip_address,
            "prev_hash": l.prev_hash,
            "entry_hash": l.entry_hash,
            "reason": l.reason,
        }
        for l in logs
    ]
