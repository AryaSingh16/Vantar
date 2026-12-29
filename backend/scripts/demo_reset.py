import asyncio
import os
import json
import httpx
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://fusion:fusion@localhost:5432/fusionbridge")

async def clear_app_data():
    print("Clearing application data...")
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE TABLE alerts CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE attack_chains CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE investigations CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE agent_insights CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE risk_scores CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE events CASCADE;"))
        await conn.execute(text("TRUNCATE TABLE entities CASCADE;"))
    await engine.dispose()
    print("Data cleared.")

async def send_demo_scenario():
    print("Injecting deterministic Cross-Domain Incident Scenario...")
    now = datetime.now(timezone.utc)
    base_time = now - timedelta(hours=1)
    
    events = [
        # T+00: normal login
        {"timestamp": (base_time).isoformat(), "event_type": "AUTHENTICATION", "user_id": "demo_user_1", "ip_address": "192.168.1.50", "details": {"success": True, "is_new_device": False, "mfa_used": True}, "source": "demo"},
        # T+02: new device
        {"timestamp": (base_time + timedelta(minutes=2)).isoformat(), "event_type": "AUTHENTICATION", "user_id": "demo_user_1", "ip_address": "192.168.1.50", "details": {"success": True, "is_new_device": True, "mfa_used": True}, "source": "demo"},
        # T+03: failed authentication burst from suspicious IP
        {"timestamp": (base_time + timedelta(minutes=3)).isoformat(), "event_type": "AUTHENTICATION", "user_id": "demo_user_1", "ip_address": "45.22.19.100", "details": {"success": False, "is_new_device": True}, "source": "demo"},
        {"timestamp": (base_time + timedelta(minutes=3, seconds=10)).isoformat(), "event_type": "AUTHENTICATION", "user_id": "demo_user_1", "ip_address": "45.22.19.100", "details": {"success": False, "is_new_device": True}, "source": "demo"},
        # T+05: cyber anomaly from that IP
        {"timestamp": (base_time + timedelta(minutes=5)).isoformat(), "event_type": "NETWORK", "ip_address": "45.22.19.100", "details": {"destination_port": 22, "protocol": 6, "flow_duration": 1500, "is_encrypted": True, "is_web_port": False}, "source": "demo", "is_attack": True},
        # T+07: successful login without MFA
        {"timestamp": (base_time + timedelta(minutes=7)).isoformat(), "event_type": "AUTHENTICATION", "user_id": "demo_user_1", "ip_address": "45.22.19.100", "details": {"success": True, "is_new_device": True, "mfa_used": False}, "source": "demo"},
        # T+08: financial transaction
        {"timestamp": (base_time + timedelta(minutes=8)).isoformat(), "event_type": "TRANSACTION", "user_id": "demo_user_1", "ip_address": "45.22.19.100", "details": {"type": "TRANSFER", "amount": 25000.0, "is_international": True}, "source": "demo"}
    ]
    
    API_URL = "http://localhost:8000/api/v1/events/ingest"
    if os.environ.get("IN_DOCKER"):
        API_URL = "http://api:8000/api/v1/events/ingest"
        
    async with httpx.AsyncClient() as client:
        for ev in events:
            try:
                await client.post(API_URL, json=ev)
                print(f"Sent {ev['event_type']} event")
                await asyncio.sleep(0.5)  # Simulate real-time stream processing
            except Exception as e:
                print(f"Failed to send: {e}")
                
    print("Demo Scenario Completed!")

async def main():
    await clear_app_data()
    await send_demo_scenario()

if __name__ == "__main__":
    asyncio.run(main())
