from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from pydantic import BaseModel
import uuid

from app.database import get_db
from app.models.investigation import Investigation, AnalystDecision
from app.schemas.common import DecisionVerdict
from app.security.rbac import get_current_user, require_analyst
from app.schemas.auth import TokenPayload
from app.services.audit import audit_service

router = APIRouter()

class DecisionCreate(BaseModel):
    decision: DecisionVerdict
    reason: str
    confidence: float = 1.0

@router.get("/", response_model=List[dict])
async def list_investigations(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(Investigation).order_by(desc(Investigation.opened_at)).limit(limit).offset(offset)
    result = await db.execute(stmt)
    invs = result.scalars().all()
    
    return [
        {
            "id": i.id,
            "investigation_id": i.investigation_id,
            "status": i.status,
            "title": i.title,
            "severity": i.severity,
            "opened_at": i.opened_at.isoformat() if i.opened_at else None
        } for i in invs
    ]

@router.get("/{investigation_id}", response_model=dict)
async def get_investigation(
    investigation_id: str, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    from app.models.alert import Alert
    from app.models.attack_chain import AttackChain, AttackChainEvent
    from app.models.event import Event
    from sqlalchemy.orm import selectinload

    stmt = select(Investigation).where(Investigation.investigation_id == investigation_id)
    result = await db.execute(stmt)
    inv = result.scalars().first()
    
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
        
    context = {}
    if inv.alert_id:
        alert_stmt = select(Alert).where(Alert.id == inv.alert_id)
        alert_res = await db.execute(alert_stmt)
        alert = alert_res.scalars().first()
        if alert:
            domains = set()
            if alert.attack_chain_id:
                domain_stmt = select(Event.event_type).join(
                    AttackChainEvent, Event.event_id == AttackChainEvent.event_id
                ).where(AttackChainEvent.attack_chain_id == alert.attack_chain_id)
                domain_res = await db.execute(domain_stmt)
                event_types = domain_res.scalars().all()
                for et in event_types:
                    if et in ["NETWORK", "ENDPOINT", "DNS"]: domains.add("CYBER")
                    elif et in ["TRANSACTION", "BENEFICIARY"]: domains.add("FINANCIAL")
                    elif et in ["AUTH", "AUTHENTICATION", "ACCOUNT", "DEVICE"]: domains.add("IDENTITY")

            context["alert"] = {
                "alert_id": alert.alert_id,
                "title": alert.title,
                "description": alert.description,
                "risk_score": alert.risk_score,
                "severity": alert.severity,
                "domains": list(domains)
            }
            if alert.attack_chain_id:
                chain_stmt = select(AttackChain).options(selectinload(AttackChain.events)).where(AttackChain.id == alert.attack_chain_id)
                chain_res = await db.execute(chain_stmt)
                chain = chain_res.scalars().first()
                if chain:
                    event_ids = [e.event_id for e in chain.events]
                    events_map = {}
                    if event_ids:
                        evt_stmt = select(Event).where(Event.event_id.in_(event_ids))
                        evt_result = await db.execute(evt_stmt)
                        events_list = evt_result.scalars().all()
                        events_map = {e.event_id: e for e in events_list}
                        
                    chain_events = []
                    for e in sorted(chain.events, key=lambda x: x.sequence_order):
                        event_obj = events_map.get(e.event_id)
                        chain_events.append({
                            "event_id": e.event_id,
                            "sequence_order": e.sequence_order,
                            "contribution_score": e.contribution_score,
                            "event_type": event_obj.event_type if event_obj else "UNKNOWN",
                            "timestamp": event_obj.timestamp.isoformat() if event_obj and event_obj.timestamp else None,
                            "details": event_obj.details if event_obj else {}
                        })
                    
                    context["attack_chain"] = {
                        "chain_id": chain.chain_id,
                        "risk_score": chain.risk_score,
                        "summary": chain.summary,
                        "events": chain_events
                    }
                    
            if alert.entity_ids and len(alert.entity_ids) > 0:
                from app.models.risk import RiskScore
                risk_stmt = select(RiskScore).where(RiskScore.entity_id.in_(alert.entity_ids)).order_by(RiskScore.calculated_at.desc()).limit(1)
                risk_res = await db.execute(risk_stmt)
                risk = risk_res.scalars().first()
                if risk:
                    context["risk_model"] = {
                        "fusion_score": risk.fusion_score,
                        "contributors": risk.contributors
                    }

    # AGENTIC AI INTEGRATION
    from app.models.investigation import AgentInsight
    insight_stmt = select(AgentInsight).where(AgentInsight.investigation_id == inv.id)
    insight_res = await db.execute(insight_stmt)
    insights = insight_res.scalars().all()
    
    # Trigger agents if they haven't run yet
    if not insights and context.get("attack_chain") and len(context["attack_chain"]["events"]) > 0:
        target_user = "UNKNOWN"
        target_account = "UNKNOWN"
        event_types = set()
        for evt in context["attack_chain"]["events"]:
            from app.models.event import Event
            evt_stmt = select(Event).where(Event.event_id == evt["event_id"])
            evt_res = await db.execute(evt_stmt)
            event_obj = evt_res.scalars().first()
            if event_obj:
                event_types.add(event_obj.event_type)
                if event_obj.user_id: target_user = event_obj.user_id
                if event_obj.account_id: target_account = event_obj.account_id
                
        from app.services.agents import trigger_agents
        await trigger_agents(db, inv.id, target_user, target_account, event_types)
        
        # Re-fetch insights
        insight_res = await db.execute(insight_stmt)
        insights = insight_res.scalars().all()
        
    context["agent_insights"] = [
        {
            "agent_type": insight.agent_type,
            "content": insight.content,
            "evidence": insight.evidence,
            "created_at": insight.created_at.isoformat() if insight.created_at else None
        } for insight in insights
    ]

    return {
        "id": inv.id,
        "investigation_id": inv.investigation_id,
        "alert_id": inv.alert_id,
        "status": inv.status,
        "title": inv.title,
        "severity": inv.severity,
        "notes": inv.notes,
        "opened_at": inv.opened_at.isoformat() if inv.opened_at else None,
        "closed_at": inv.closed_at.isoformat() if inv.closed_at else None,
        "verdict": inv.verdict,
        "verdict_reason": inv.verdict_reason,
        "context": context
    }

class InvestigationCreate(BaseModel):
    alert_id: str

@router.post("/", response_model=dict)
async def create_investigation(
    req: InvestigationCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    from app.models.alert import Alert
    
    # Get the alert
    stmt = select(Alert).where(Alert.alert_id == req.alert_id)
    result = await db.execute(stmt)
    alert = result.scalars().first()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
        
    inv_stmt = select(Investigation).where(Investigation.alert_id == alert.id)
    inv_res = await db.execute(inv_stmt)
    existing_inv = inv_res.scalars().first()
    
    if existing_inv:
        return {"investigation_id": existing_inv.investigation_id}
        
    new_inv = Investigation(
        investigation_id=str(uuid.uuid4()),
        alert_id=alert.id,
        status="IN_PROGRESS",
        title=f"Investigation: {alert.title}",
        severity=alert.severity,
    )
    db.add(new_inv)
    await db.flush()

    await audit_service.log_event(
        db,
        action="INVESTIGATION_OPENED",
        resource_type="INVESTIGATION",
        user_id=int(current_user.sub) if current_user.sub.isdigit() else None,
        resource_id=new_inv.investigation_id,
        after_state={"status": new_inv.status, "alert_id": alert.alert_id}
    )
    await db.commit()
    
    return {"investigation_id": new_inv.investigation_id}

@router.post("/{investigation_id}/decisions")
async def add_decision(
    investigation_id: str, 
    decision: DecisionCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(require_analyst)
):
    stmt = select(Investigation).where(Investigation.investigation_id == investigation_id)
    result = await db.execute(stmt)
    inv = result.scalars().first()
    
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
        
    new_decision = AnalystDecision(
        decision_id=str(uuid.uuid4()),
        investigation_id=inv.id,
        analyst_id=int(current_user.sub) if current_user.sub.isdigit() else 0,
        decision=decision.decision,
        reason=decision.reason,
        confidence=decision.confidence
    )
    db.add(new_decision)
    
    old_status = inv.status
    inv.verdict = decision.decision
    inv.status = "CLOSED_FRAUD" if decision.decision == DecisionVerdict.CONFIRMED_FRAUD else "CLOSED_LEGITIMATE"
    inv.verdict_reason = decision.reason
    
    await audit_service.log_event(
        db,
        action="INVESTIGATION_STATUS_CHANGED",
        resource_type="INVESTIGATION",
        user_id=int(current_user.sub) if current_user.sub.isdigit() else None,
        resource_id=inv.investigation_id,
        before_state={"status": old_status},
        after_state={"status": inv.status, "verdict": str(decision.decision)},
        reason=decision.reason
    )
    await db.commit()
    
    return {"status": "success", "decision_id": new_decision.decision_id}
