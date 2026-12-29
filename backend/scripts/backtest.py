import asyncio
import os
import sys
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import async_session_maker
from app.models.investigation import Investigation
from app.models.event import Event
from app.schemas.common import DecisionVerdict

async def run_backtest():
    async with async_session_maker() as session:
        # 1. Total events
        from sqlalchemy import func
        events_count = await session.scalar(select(func.count(Event.id)))
        
        # 2. Total alerts/investigations
        invs = await session.execute(select(Investigation))
        investigations = invs.scalars().all()
        
        total_invs = len(investigations)
        alerts_per_1000 = (total_invs / events_count * 1000) if events_count else 0
        
        # 3. Analyst Decisions
        true_positives = len([i for i in investigations if i.verdict == DecisionVerdict.CONFIRMED_FRAUD])
        false_positives = len([i for i in investigations if i.verdict == DecisionVerdict.FALSE_POSITIVE])
        total_decided = true_positives + false_positives
        
        tp_rate = (true_positives / total_decided * 100) if total_decided else 0
        
        print("=== Alert Quality & Backtest Metrics ===")
        print(f"Total Events Processed: {events_count}")
        print(f"Total Alerts Generated: {total_invs}")
        print(f"Alerts per 1,000 events: {alerts_per_1000:.2f}")
        print("-" * 40)
        print(f"Total Analyst Decisions: {total_decided}")
        print(f"True Positives (Confirmed Fraud): {true_positives}")
        print(f"False Positives (Legitimate): {false_positives}")
        print(f"% of Alerts Confirmed True: {tp_rate:.1f}%")
        print("========================================")

if __name__ == "__main__":
    asyncio.run(run_backtest())
