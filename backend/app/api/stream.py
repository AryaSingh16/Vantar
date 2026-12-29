import asyncio
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.event import Event

router = APIRouter()

@router.get("/")
async def stream_dashboard(
    request: Request, 
    db: AsyncSession = Depends(get_db)
):
    """
    Server-Sent Events endpoint for real-time live signal stream.
    """
    async def event_generator():
        last_timestamp = datetime.now(timezone.utc)
        
        while True:
            if await request.is_disconnected():
                break

            try:
                await db.rollback()
                # Fetch events newer than the last timestamp
                # Fetch recent fusion score to keep graph consistent with alerts
                from datetime import timedelta
                from app.models.risk import RiskScore
                recent_time = datetime.now(timezone.utc) - timedelta(seconds=15)
                risk_stmt = select(RiskScore).where(RiskScore.calculated_at > recent_time)
                risk_res = await db.execute(risk_stmt)
                recent_scores = risk_res.scalars().all()
                fusion_velocity = max((r.fusion_score for r in recent_scores), default=0.0) * 100

                stmt = select(Event).where(Event.timestamp > last_timestamp).order_by(Event.timestamp.asc())
                res = await db.execute(stmt)
                new_events = res.scalars().all()
                
                if new_events:
                    for ev in new_events:
                        sig_type = "CYBER" if ev.event_type == "NETWORK" else ("FINANCIAL" if ev.event_type == "TRANSACTION" else "IDENTITY")
                        
                        text_desc = f"{ev.event_type} - {ev.ip_address or ev.user_id or 'Unknown'}"
                        if sig_type == "CYBER":
                            port = 443 if ev.details.get('is_web_port') else (3389 if ev.event_type == 'ENDPOINT' else 53)
                            protocol = "TCP" if ev.details.get('is_encrypted') else "UDP"
                            severity = ev.severity or "MEDIUM"
                            text_desc = f"Port: {port} | Protocol: {protocol} | Severity: {severity}"
                        elif sig_type == "FINANCIAL":
                            account = ev.account_id or "Unknown"
                            risk_flag = "FLAGGED" if (ev.risk_signal or 0) > 0.5 else "NORMAL"
                            score = ev.risk_signal or 0.0
                            text_desc = f"Acc: {account} | Risk: {risk_flag} | Score: {score:.2f}"
                        elif sig_type == "IDENTITY":
                            text_desc = f"Auth {'Success' if ev.details.get('success') else 'Failed'}"

                        payload = {
                            "id": str(ev.event_id),
                            "domain": sig_type,
                            "message": text_desc,
                            "timestamp": ev.timestamp.isoformat(),
                            "severity": ev.severity or "MEDIUM",
                            "fusion_velocity": fusion_velocity
                        }
                        
                        yield f"data: {json.dumps(payload)}\n\n"
                        
                        if ev.timestamp > last_timestamp:
                            last_timestamp = ev.timestamp
                else:
                    # Prevent proxy/Traefik timeout on idle by sending SSE comment
                    yield ": keep-alive\n\n"
                        
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"SSE error: {e}")
                
            await asyncio.sleep(1.0)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
