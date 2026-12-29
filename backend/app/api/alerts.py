from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Dict, Any

from app.database import get_db
from app.models.alert import Alert
from app.schemas.alerts import AlertResponse

from app.security.rbac import get_current_user, require_analyst
from app.schemas.auth import TokenPayload
from app.services.audit import audit_service

router = APIRouter()

@router.get("/", response_model=List[dict])
async def list_alerts(
    limit: int = 50, 
    offset: int = 0, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(Alert).order_by(desc(Alert.created_at)).limit(limit).offset(offset)
    result = await db.execute(stmt)
    alerts = result.scalars().all()
    
    from app.models.attack_chain import AttackChainEvent
    from app.models.event import Event
    
    response = []
    for a in alerts:
        domains = set()
        if a.attack_chain_id:
            domain_stmt = select(Event.event_type).join(
                AttackChainEvent, AttackChainEvent.event_id == Event.event_id
            ).where(AttackChainEvent.attack_chain_id == a.attack_chain_id)
            domain_res = await db.execute(domain_stmt)
            event_types = domain_res.scalars().all()
            for et in event_types:
                if et in ["NETWORK", "ENDPOINT", "DNS"]: domains.add("CYBER")
                elif et in ["TRANSACTION", "BENEFICIARY"]: domains.add("FINANCIAL")
                elif et in ["AUTH", "AUTHENTICATION", "ACCOUNT", "DEVICE"]: domains.add("IDENTITY")
        
        response.append({
            "id": a.id,
            "alert_id": a.alert_id,
            "severity": a.severity,
            "status": a.status,
            "title": a.title,
            "risk_score": a.risk_score,
            "domains": list(domains),
            "created_at": a.created_at.isoformat() if a.created_at else None
        })
    return response

@router.get("/{alert_id}", response_model=dict)
async def get_alert(
    alert_id: str, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(Alert).where(Alert.alert_id == alert_id)
    result = await db.execute(stmt)
    alert = result.scalars().first()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
        
    return {
        "id": alert.id,
        "alert_id": alert.alert_id,
        "severity": alert.severity,
        "status": alert.status,
        "title": alert.title,
        "description": alert.description,
        "entity_ids": alert.entity_ids,
        "risk_score": alert.risk_score,
        "attack_chain_id": alert.attack_chain_id,
        "created_at": alert.created_at.isoformat() if alert.created_at else None
    }

@router.patch("/{alert_id}/status")
async def update_alert_status(
    alert_id: str,
    payload: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(require_analyst)
):
    """Update alert status with audit logging and hash chaining."""
    new_status = payload.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="Missing required field: status")

    stmt = select(Alert).where(Alert.alert_id == alert_id)
    res = await db.execute(stmt)
    alert = res.scalars().first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    old_status = alert.status
    alert.status = str(new_status)

    await audit_service.log_event(
        db,
        action="ALERT_STATUS_CHANGED",
        resource_type="ALERT",
        user_id=int(current_user.sub) if current_user.sub.isdigit() else None,
        resource_id=alert.alert_id,
        before_state={"status": old_status},
        after_state={"status": alert.status},
        reason=payload.get("reason", "Analyst status update")
    )
    await db.commit()
    return {"status": "success", "alert_id": alert.alert_id, "new_status": alert.status}
