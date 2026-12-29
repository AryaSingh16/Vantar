from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List

from app.database import get_db
from app.models.risk import RiskScore
from app.security.rbac import get_current_user
from app.schemas.auth import TokenPayload

router = APIRouter()

@router.get("/scores", response_model=List[dict])
async def get_recent_risk_scores(
    limit: int = 50, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(RiskScore).order_by(desc(RiskScore.calculated_at)).limit(limit)
    result = await db.execute(stmt)
    scores = result.scalars().all()
    
    return [
        {
            "id": s.id,
            "entity_id": s.entity_id,
            "entity_type": s.entity_type,
            "risk_level": s.risk_level,
            "fusion_score": s.fusion_score,
            "calculated_at": s.calculated_at.isoformat() if s.calculated_at else None
        } for s in scores
    ]
