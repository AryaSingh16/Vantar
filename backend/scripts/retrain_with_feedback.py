import asyncio
import os
import sys
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import async_session_maker
from app.models.investigation import Investigation, AnalystDecision
from app.models.alert import Alert
from app.schemas.common import DecisionVerdict

async def human_in_the_loop_retraining():
    """
    Stub retraining job demonstrating the Model Risk Management feedback loop.
    Pulls analyst decisions and generates a delta dataset for continuous learning.
    """
    print("=== Human-in-the-loop Model Retraining ===")
    
    async with async_session_maker() as session:
        # Fetch all closed investigations with a fraud/legit verdict
        stmt = select(Investigation).where(
            Investigation.verdict.in_([DecisionVerdict.CONFIRMED_FRAUD, DecisionVerdict.FALSE_POSITIVE])
        )
        res = await session.execute(stmt)
        investigations = res.scalars().all()
        
        if not investigations:
            print("No analyst feedback available for retraining yet.")
            return
            
        print(f"Found {len(investigations)} labeled examples from analyst feedback.")
        
        labeled_examples = []
        for inv in investigations:
            # We would typically join Alert -> AttackChain -> Events
            # and re-label the events based on the analyst's verdict
            label = 1 if inv.verdict == DecisionVerdict.CONFIRMED_FRAUD else 0
            
            labeled_examples.append({
                "investigation_id": inv.investigation_id,
                "alert_id": inv.alert_id,
                "analyst_label": label
            })
            
        print("Delta dataset constructed.")
        print("In a full active learning setup, this delta would be merged into the training pool and models retrained.")
        print("Mocking retraining process...")
        
        # In a real implementation we would call ml_pipeline.train_models(updated_dataset)
        await asyncio.sleep(1)
        
        print("Models successfully updated with analyst feedback. Drift metrics recalibrated.")

if __name__ == "__main__":
    asyncio.run(human_in_the_loop_retraining())
