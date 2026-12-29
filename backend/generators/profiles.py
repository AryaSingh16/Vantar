import random
import uuid
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class UserProfile:
    user_id: str
    name: str
    email: str
    department: str
    risk_level: str
    typical_location: dict
    typical_devices: List[str]
    typical_work_hours: tuple
    typical_transaction_range: tuple

@dataclass
class DeviceProfile:
    device_id: str
    device_type: str
    os: str
    browser: str
    owner_user_id: str
    first_seen: str

@dataclass
class AccountProfile:
    account_id: str
    owner_user_id: str
    account_type: str
    typical_balance: float
    typical_transaction_range: tuple
    beneficiaries: List[str]

@dataclass
class IPProfile:
    ip_address: str
    geo_lat: float
    geo_lon: float
    country: str
    city: str
    is_vpn: bool
    is_tor: bool
    is_datacenter: bool
    asn_type: str

def generate_profiles(rng: random.Random, config) -> Dict[str, list]:
    departments = ["HR", "Engineering", "Sales", "Marketing", "Finance", "IT"]
    countries = [
        {"c": "US", "city": "New York", "lat": 40.7128, "lon": -74.0060},
        {"c": "US", "city": "San Francisco", "lat": 37.7749, "lon": -122.4194},
        {"c": "UK", "city": "London", "lat": 51.5074, "lon": -0.1278},
        {"c": "IN", "city": "Bangalore", "lat": 12.9716, "lon": 77.5946}
    ]
    
    users = []
    for _ in range(config.num_users):
        loc = rng.choice(countries)
        users.append(UserProfile(
            user_id=str(uuid.UUID(int=rng.getrandbits(128))),
            name=f"User_{rng.randint(1000, 9999)}",
            email=f"user{rng.randint(1000,9999)}@example.com",
            department=rng.choice(departments),
            risk_level=rng.choices(["normal", "elevated", "high"], weights=[0.8, 0.15, 0.05])[0],
            typical_location=loc,
            typical_devices=[],
            typical_work_hours=(rng.randint(7, 10), rng.randint(16, 19)),
            typical_transaction_range=(rng.uniform(10, 100), rng.uniform(500, 5000))
        ))
        
    devices = []
    for _ in range(config.num_devices):
        owner = rng.choice(users)
        device_id = str(uuid.UUID(int=rng.getrandbits(128)))
        devices.append(DeviceProfile(
            device_id=device_id,
            device_type=rng.choice(["laptop", "mobile", "desktop"]),
            os=rng.choice(["Windows 10", "macOS", "iOS", "Android"]),
            browser=rng.choice(["Chrome", "Firefox", "Safari", "Edge"]),
            owner_user_id=owner.user_id,
            first_seen="2023-01-01T00:00:00Z"
        ))
        owner.typical_devices.append(device_id)

    accounts = []
    for _ in range(config.num_accounts):
        owner = rng.choice(users)
        accounts.append(AccountProfile(
            account_id=str(uuid.UUID(int=rng.getrandbits(128))),
            owner_user_id=owner.user_id,
            account_type=rng.choice(["checking", "savings", "corporate"]),
            typical_balance=rng.uniform(1000, 100000),
            typical_transaction_range=owner.typical_transaction_range,
            beneficiaries=[str(uuid.UUID(int=rng.getrandbits(128))) for _ in range(rng.randint(1, 5))]
        ))
        
    ips = []
    for _ in range(1000):
        loc = rng.choice(countries)
        ips.append(IPProfile(
            ip_address=f"{rng.randint(1, 255)}.{rng.randint(1, 255)}.{rng.randint(1, 255)}.{rng.randint(1, 255)}",
            geo_lat=loc["lat"],
            geo_lon=loc["lon"],
            country=loc["c"],
            city=loc["city"],
            is_vpn=rng.random() < 0.05,
            is_tor=rng.random() < 0.01,
            is_datacenter=rng.random() < 0.1,
            asn_type=rng.choice(["isp", "hosting", "business"])
        ))
        
    return {
        "users": users,
        "devices": devices,
        "accounts": accounts,
        "ips": ips
    }
