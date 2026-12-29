import random
import uuid
from datetime import datetime, timedelta, timezone

def _create_attack_event(rng, event_type, timestamp, user, ip, scenario_id, details=None, account=None):
    return {
        "event_id": str(uuid.UUID(int=rng.getrandbits(128))),
        "timestamp": timestamp.isoformat(),
        "event_type": event_type,
        "source": "synthetic_attack",
        "schema_version": "1.0",
        "user_id": user.user_id if user else None,
        "device_id": rng.choice(user.typical_devices) if user and user.typical_devices else None,
        "ip_address": ip.ip_address if ip else None,
        "geo_latitude": ip.geo_lat if ip else None,
        "geo_longitude": ip.geo_lon if ip else None,
        "geo_country": ip.country if ip else None,
        "geo_city": ip.city if ip else None,
        "account_id": account.account_id if account else None,
        "risk_signal": rng.uniform(0.7, 1.0),
        "severity": rng.choice(["HIGH", "CRITICAL"]),
        "is_attack": True,
        "attack_scenario_id": scenario_id,
        "details": details or {},
        "metadata": {}
    }

def generate_attack_scenarios(rng: random.Random, profiles: dict, config) -> list:
    events = []
    users = profiles["users"]
    accounts = profiles["accounts"]
    ips = profiles["ips"]
    
    start_dt = datetime.fromisoformat(config.start_time.replace("Z", "+00:00"))
    
    # Simple ATO scenario
    for _ in range(5):
        scenario_id = f"ato_{str(uuid.uuid4())[:8]}"
        user = rng.choice(users)
        bad_ip = rng.choice([ip for ip in ips if ip.is_vpn or ip.is_tor] or ips)
        account = rng.choice([a for a in accounts if a.owner_user_id == user.user_id] or accounts)
        
        t = start_dt + timedelta(hours=rng.uniform(0, config.duration_hours))
        
        # Failed auths
        for i in range(5):
            events.append(_create_attack_event(rng, "AUTHENTICATION", t + timedelta(minutes=i), user, bad_ip, scenario_id, {"action": "login", "status": "failure"}))
            
        # Success auth
        t += timedelta(minutes=6)
        events.append(_create_attack_event(rng, "AUTHENTICATION", t, user, bad_ip, scenario_id, {"action": "login", "status": "success"}))
        
        # Tx
        t += timedelta(minutes=10)
        events.append(_create_attack_event(rng, "TRANSACTION", t, user, bad_ip, scenario_id, {"amount": 50000.0, "beneficiary_id": "new_bene"}, account))
        
    return events
