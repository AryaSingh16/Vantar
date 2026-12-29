from fastapi import APIRouter, HTTPException, BackgroundTasks
import logging
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import Depends

from app.database import get_db
from app.models.event import Event
from app.ml.pipeline import ml_pipeline

from app.security.rbac import get_current_user, require_admin
from app.schemas.auth import TokenPayload

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/train")
async def train_models(
    background_tasks: BackgroundTasks, 
    db: AsyncSession = Depends(get_db),
    current_user: TokenPayload = Depends(require_admin)
):
    """
    Trigger training of the ML models using the events currently in the database.
    """
    # In a production app, we would query and stream this in chunks, but for this
    # prototype, we'll load the data into memory.
    stmt = select(Event).limit(50000)
    result = await db.execute(stmt)
    events = result.scalars().all()
    
    if not events:
        raise HTTPException(status_code=400, detail="No events found to train on")
        
    df = pd.DataFrame([
        {
            "event_id": e.event_id,
            "timestamp": e.timestamp,
            "event_type": e.event_type,
            "details": e.details,
            "is_attack": e.is_attack
        }
        for e in events
    ])
    
    def background_train(df):
        logger.info(f"Starting ML training on {len(df)} events...")
        results = ml_pipeline.train_models(df)
        logger.info(f"ML training complete: {results}")
        
    background_tasks.add_task(background_train, df)
    
    return {"status": "Training started in background", "num_events": len(events)}
