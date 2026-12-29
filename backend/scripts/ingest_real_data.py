import asyncio
import os
import json
import httpx
from datetime import datetime
from app.config import get_settings

from adapters.cyber_adapter import process_cic_ids2017_directory
from adapters.financial_adapter import process_paysim

settings = get_settings()

async def send_event(client, event, api_url):
    try:
        resp = await client.post(api_url, json=event)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"Failed to ingest event {event.get('event_id')}: {e}")
        return False

async def main():
    print("Starting Data Fusion Ingestion...")
    base_time = datetime.utcnow()
    
    # 1. Parse Cyber Data
    cyber_dir = os.path.join("datasets", "cyber")
    cyber_events, metrics = process_cic_ids2017_directory(cyber_dir, base_time)
    print(f"Parsed {len(cyber_events)} cyber events.")
    
    # 2. Extract IPs to synthesize linkage
    # For a realistic scenario, we map specific user/account IDs to specific IPs that were attacking
    synthetic_mapping = {
        "C123456789": "192.168.10.50",
        "C987654321": "10.0.2.15"
    }
    
    # 3. Parse Financial Data
    fin_file = os.path.join("datasets", "financial", "paysim_sample.csv")
    fin_events = process_paysim(fin_file, base_time, synthetic_mapping)
    print(f"Parsed {len(fin_events)} financial events.")
    
    # Combine and sort by timestamp
    all_events = cyber_events + fin_events
    all_events.sort(key=lambda x: x["timestamp"])
    
    if not all_events:
        print("No events found. Please download datasets to datasets/ directory.")
        return
        
    print(f"Ingesting {len(all_events)} combined events into the pipeline...")
    api_url = f"http://{settings.API_HOST}:{settings.API_PORT}/api/v1/events/ingest"
    
    async with httpx.AsyncClient() as client:
        # Ingest in chunks
        chunk_size = 50
        for i in range(0, len(all_events), chunk_size):
            chunk = all_events[i:i+chunk_size]
            tasks = [send_event(client, evt, api_url) for evt in chunk]
            results = await asyncio.gather(*tasks)
            successes = sum(1 for r in results if r)
            print(f"Ingested {successes}/{len(chunk)} events in chunk {i//chunk_size + 1}")
            
    print("Data Fusion Ingestion Complete.")

if __name__ == "__main__":
    asyncio.run(main())
