import asyncio
import os
import argparse
from datetime import datetime, timezone
import httpx

from scripts.generate_training_data import generate_training_dataset
from app.security.jwt import create_access_token

async def replay_events(speed_multiplier=1.0):
    print(f"Starting Real-Time Replay at {speed_multiplier}x speed...")
    
    API_URL = "http://api:8000/api/v1/events/ingest"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Loop forever
        iteration = 1
        while True:
            print(f"--- Starting Replay Loop {iteration} ---")
            
            # Generate fresh token each loop to avoid expiration
            token = create_access_token(user_id=1, email="admin@vantar.io", role="ADMIN")
            headers = {"Authorization": f"Bearer {token}"}
            
            all_events = generate_training_dataset()
            
            if not all_events:
                print("No events generated!")
                await asyncio.sleep(5)
                continue
                
            attack_indices = [i for i, e in enumerate(all_events) if e.get('is_attack')]
            if attack_indices:
                target_idx = attack_indices[-10] if len(attack_indices) >= 10 else attack_indices[0]
                start_idx = max(0, target_idx - 150)
                end_idx = min(len(all_events), target_idx + 50)
                all_events = all_events[start_idx:end_idx]
            else:
                all_events = all_events[-200:]
                
            all_events.sort(key=lambda x: x['timestamp'])
            
            for i, ev in enumerate(all_events):
                import uuid
                ev['timestamp'] = datetime.now(timezone.utc).isoformat()
                ev['event_id'] = str(uuid.uuid4())
                if ev.get('attack_scenario_id'):
                    ev['attack_scenario_id'] = f"{ev['attack_scenario_id']}_{iteration}"
                try:
                    resp = await client.post(API_URL, json=ev, headers=headers)
                    if resp.status_code == 202:
                        print(f"[Loop {iteration} - {i+1}/{len(all_events)}] Ingested {ev.get('event_type')} from {ev.get('ip_address', 'Unknown')}")
                    else:
                        print(f"[Loop {iteration} - {i+1}/{len(all_events)}] Failed to ingest: HTTP {resp.status_code} - {resp.text}")
                except Exception as e:
                    print(f"Network Error: {type(e).__name__} - {str(e)}")
                    
                # Base sleep of 0.5s to ensure system stability even at high speed
                # This acts as a sane rate limit (max ~10-20 events per sec at high speeds)
                base_sleep = max(0.05, 1.0 / speed_multiplier)
                await asyncio.sleep(base_sleep)
            
            iteration += 1

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--speed", type=float, default=1.0, help="Replay speed multiplier")
    args = parser.parse_args()
    asyncio.run(replay_events(args.speed))
