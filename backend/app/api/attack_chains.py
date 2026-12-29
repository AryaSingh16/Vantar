from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from typing import List

from app.database import get_db
from app.models.attack_chain import AttackChain, AttackChainEvent

from app.security.rbac import get_current_user
from app.schemas.auth import TokenPayload

router = APIRouter()

@router.get("/", response_model=List[dict])
async def list_attack_chains(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(AttackChain).order_by(desc(AttackChain.detected_at)).limit(limit).offset(offset)
    result = await db.execute(stmt)
    chains = result.scalars().all()
    
    return [
        {
            "id": c.id,
            "chain_id": c.chain_id,
            "status": c.status,
            "severity": c.severity,
            "risk_score": c.risk_score,
            "summary": c.summary,
            "entity_ids": c.entity_ids,
            "started_at": c.started_at.isoformat() if c.started_at else None,
            "detected_at": c.detected_at.isoformat() if c.detected_at else None,
        } for c in chains
    ]

@router.get("/{chain_id_or_pk}", response_model=dict)
async def get_attack_chain(
    chain_id_or_pk: str, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(AttackChain).options(selectinload(AttackChain.events))
    if chain_id_or_pk.isdigit():
        stmt = stmt.where(AttackChain.id == int(chain_id_or_pk))
    else:
        stmt = stmt.where(AttackChain.chain_id == chain_id_or_pk)
        
    result = await db.execute(stmt)
    chain = result.scalars().first()
    
    if not chain:
        raise HTTPException(status_code=404, detail="Attack chain not found")
        
    from app.models.event import Event
    event_ids = [e.event_id for e in chain.events]
    
    events_map = {}
    if event_ids:
        evt_stmt = select(Event).where(Event.event_id.in_(event_ids))
        evt_result = await db.execute(evt_stmt)
        events_list = evt_result.scalars().all()
        events_map = {e.event_id: e for e in events_list}
        
    domains = set()
    events = []
    for e in sorted(chain.events, key=lambda x: x.sequence_order):
        event_obj = events_map.get(e.event_id)
        if event_obj:
            et = event_obj.event_type
            if et in ["NETWORK", "ENDPOINT", "DNS"]: domains.add("CYBER")
            elif et in ["TRANSACTION", "BENEFICIARY"]: domains.add("FINANCIAL")
            elif et in ["AUTH", "AUTHENTICATION", "ACCOUNT", "DEVICE"]: domains.add("IDENTITY")
        events.append({
            "event_id": e.event_id,
            "sequence_order": e.sequence_order,
            "contribution_score": e.contribution_score,
            "event_type": event_obj.event_type if event_obj else "UNKNOWN",
            "timestamp": event_obj.timestamp.isoformat() if event_obj and event_obj.timestamp else None,
            "details": event_obj.details if event_obj else {}
        })
        
    return {
        "id": chain.id,
        "chain_id": chain.chain_id,
        "status": chain.status,
        "severity": chain.severity,
        "risk_score": chain.risk_score,
        "summary": chain.summary,
        "domains": list(domains),
        "entity_ids": chain.entity_ids,
        "started_at": chain.started_at.isoformat() if chain.started_at else None,
        "detected_at": chain.detected_at.isoformat() if chain.detected_at else None,
        "events": events
    }
