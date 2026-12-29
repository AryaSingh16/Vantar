from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List

from app.database import get_db
from app.models.entity import Entity, EntityRelationship

from app.security.rbac import get_current_user
from app.schemas.auth import TokenPayload

from app.services.mule_detection import detect_mule_networks

router = APIRouter()

@router.get("/mule-networks", response_model=List[dict])
async def get_mule_networks(
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    """Detect and return likely mule networks via graph community detection."""
    return await detect_mule_networks(db)

@router.get("/", response_model=List[dict])
async def list_entities(
    type: str = None, 
    limit: int = 50, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(Entity)
    if type:
        stmt = stmt.where(Entity.entity_type == type)
        
    stmt = stmt.order_by(desc(Entity.risk_score)).limit(limit)
    result = await db.execute(stmt)
    entities = result.scalars().all()
    
    return [
        {
            "id": e.id,
            "entity_type": e.entity_type,
            "entity_value": e.entity_value,
            "risk_score": e.risk_score,
            "event_count": e.event_count,
            "last_seen": e.last_seen.isoformat() if e.last_seen else None
        } for e in entities
    ]

@router.get("/{entity_id}/graph", response_model=dict)
async def get_entity_graph(
    entity_id: int, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(get_current_user)
):
    stmt = select(EntityRelationship).where(
        (EntityRelationship.source_entity_id == entity_id) | 
        (EntityRelationship.target_entity_id == entity_id)
    )
    result = await db.execute(stmt)
    rels = result.scalars().all()
    
    # Collect all unique entity IDs in this subgraph
    entity_ids = set([entity_id])
    for r in rels:
        entity_ids.add(r.source_entity_id)
        entity_ids.add(r.target_entity_id)
        
    # Fetch those entities
    ent_stmt = select(Entity).where(Entity.id.in_(entity_ids))
    ent_result = await db.execute(ent_stmt)
    nodes = ent_result.scalars().all()
    
    return {
        "nodes": [
            {
                "id": str(n.id),
                "label": n.entity_value,
                "type": n.entity_type,
                "risk_score": n.risk_score
            } for n in nodes
        ],
        "links": [
            {
                "source": str(r.source_entity_id),
                "target": str(r.target_entity_id),
                "relationship_type": r.relationship_type,
                "strength": r.strength
            } for r in rels
        ]
    }
