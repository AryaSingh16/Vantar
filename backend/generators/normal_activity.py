import random
import uuid
from datetime import datetime, timedelta, timezone

def generate_normal_activity(rng: random.Random, profiles: dict, config) -> list:
    events = []
    users = profiles["users"]
    accounts = profiles["accounts"]
    ips = profiles["ips"]
    
    start_dt = datetime.fromisoformat(config.start_time.replace("Z", "+00:00"))
    
    num_normal_events = int(config.num_events * (1 - config.attack_ratio))
    
    for _ in range(num_normal_events):
        event_time = start_dt + timedelta(hours=rng.uniform(0, config.duration_hours))
        user = rng.choice(users)
        device_id = rng.choice(user.typical_devices) if user.typical_devices else None
        ip = rng.choice(ips)
        
        event_type = rng.choices(
            ["AUTHENTICATION", "NETWORK", "ENDPOINT", "TRANSACTION"], 
            weights=[0.3, 0.4, 0.2, 0.1]
        )[0]
        
        event_id = str(uuid.UUID(int=rng.getrandbits(128)))
        
        base_event = {
            "event_id": event_id,
            "timestamp": event_time.isoformat(),
            "event_type": event_type,
            "source": "synthetic_normal",
            "schema_version": "1.0",
            "user_id": user.user_id,
            "device_id": device_id,
            "ip_address": ip.ip_address,
            "geo_latitude": ip.geo_lat,
            "geo_longitude": ip.geo_lon,
            "geo_country": ip.country,
            "geo_city": ip.city,
            "risk_signal": rng.uniform(0, 0.2),
            "severity": "LOW",
            "is_attack": False,
            "attack_scenario_id": None,
            "details": {},
            "metadata": {}
        }
        
        if event_type == "TRANSACTION":
            user_accounts = [a for a in accounts if a.owner_user_id == user.user_id]
            account = rng.choice(user_accounts) if user_accounts else None
            if account:
                base_event["account_id"] = account.account_id
                base_event["details"] = {
                    "amount": rng.uniform(*account.typical_transaction_range),
                    "beneficiary_id": rng.choice(account.beneficiaries) if account.beneficiaries else str(uuid.UUID(int=rng.getrandbits(128))),
                    "currency": "USD"
                }
        elif event_type == "AUTHENTICATION":
            base_event["details"] = {
                "action": rng.choice(["login", "logout"]),
                "status": "success"
            }
        elif event_type == "ENDPOINT":
            base_event["details"] = {
                "process_name": rng.choice(["chrome.exe", "outlook.exe", "excel.exe"]),
                "action": "process_start"
            }
            
        events.append(base_event)
        
    return events
