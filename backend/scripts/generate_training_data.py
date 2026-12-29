import random
import uuid
from datetime import datetime, timedelta
import json
import os
import numpy as np

def benford_amount():
    return round(np.random.lognormal(mean=4.0, sigma=1.5), 2)

def generate_training_dataset(seed=42, num_users=150, days=7):
    random.seed(seed)
    np.random.seed(seed)
    
    start_time = datetime(2026, 1, 1, 0, 0, 0)
    end_time = start_time + timedelta(days=days)
    
    users = [f"U{i}" for i in range(1, num_users + 1)]
    ips = [f"192.168.1.{i}" for i in range(1, 41)] + [f"10.0.{i}.{j}" for i in range(1, 5) for j in range(1, 20)]
    accounts = [f"ACC{i}" for i in range(1, 81)]
    devices = [f"DEV{i}" for i in range(1, 26)]
    
    events = []
    
    def add_event(timestamp, ev_type, user_id, ip, device_id, account_id, is_attack, details):
        # Compute risk_signal based on observable fields only
        risk_signal = 0.1
        
        # Identity / Auth
        if ev_type == 'AUTHENTICATION':
            if details.get('success') is False:
                risk_signal += 0.3
            if details.get('is_new_device') is True:
                risk_signal += 0.2
        elif ev_type == 'ACCOUNT' and details.get('action') == 'created':
            risk_signal += 0.2
            
        # Cyber / Network
        if ev_type == 'NETWORK':
            if details.get('is_encrypted') is False:
                risk_signal += 0.4
            if details.get('flow_duration', 0) > 60:
                risk_signal += 0.2
                
        # Financial / Transaction
        if ev_type == 'TRANSACTION':
            amt = details.get('amount', 0)
            if amt > 50000:
                risk_signal += 0.4
            elif amt > 10000:
                risk_signal += 0.2
            if details.get('type') == 'CASH_OUT':
                risk_signal += 0.3
                
        # Normalize
        risk_signal = max(0.0, min(1.0, risk_signal + random.uniform(-0.05, 0.05)))
        
        if risk_signal >= 0.8:
            severity = "CRITICAL"
        elif risk_signal >= 0.5:
            severity = "HIGH"
        elif risk_signal >= 0.2:
            severity = "MEDIUM"
        else:
            severity = "LOW"
            
        events.append({
            "event_id": str(uuid.uuid4()),
            "timestamp": timestamp.isoformat() + "Z",
            "event_type": ev_type,
            "source": "synthetic_generator",
            "schema_version": "1.0",
            "user_id": user_id,
            "ip_address": ip,
            "device_id": device_id,
            "account_id": account_id,
            "risk_signal": round(risk_signal, 2),
            "severity": severity,
            "details": details,
            "is_attack": is_attack
        })

    print("Generating Benign Patterns...")
    
    for _ in range(500):
        t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
        if t.hour < 8 or t.hour > 18:
            t = t.replace(hour=random.randint(9, 17))
        u = random.choice(users)
        ip = random.choice(ips[:40])
        dev = random.choice(devices)
        acc = random.choice(accounts)
        add_event(t, 'TRANSACTION', u, ip, dev, acc, False, {'amount': round(np.random.lognormal(mean=10.0, sigma=0.5), 2), 'type': 'TRANSFER'})

    for _ in range(300):
        t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
        u = random.choice(users)
        ip = random.choice(ips)
        dev = random.choice(devices)
        acc = random.choice(accounts)
        add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': False})
        t += timedelta(minutes=random.randint(1, 5))
        add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': False})
        t += timedelta(minutes=random.randint(1, 5))
        add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': True, 'is_new_device': False})
        t += timedelta(minutes=random.randint(5, 30))
        add_event(t, 'TRANSACTION', u, ip, dev, acc, False, {'amount': benford_amount(), 'type': 'PAYMENT'})

    for _ in range(200):
        t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
        u = random.choice(users)
        ip = random.choice(ips[40:])
        dev = str(uuid.uuid4())[:8]
        acc = random.choice(accounts)
        add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': True, 'is_new_device': True})
        t += timedelta(minutes=random.randint(10, 120))
        for _ in range(random.randint(1, 4)):
            add_event(t, 'TRANSACTION', u, ip, dev, acc, False, {'amount': benford_amount(), 'type': 'PAYMENT'})
            t += timedelta(minutes=random.randint(5, 60))

    for _ in range(100):
        u = random.choice(users[:10])
        for _ in range(20):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            ip = random.choice(ips)
            dev = random.choice(devices)
            acc = random.choice(accounts)
            add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': True, 'is_new_device': False})
            t += timedelta(minutes=random.randint(1, 10))
            add_event(t, 'NETWORK', u, ip, dev, acc, False, {'is_encrypted': True, 'is_web_port': False, 'flow_duration': random.uniform(10, 120)})

    for _ in range(50):
        u = random.choice(users[10:20])
        for day in range(days):
            t = start_time + timedelta(days=day, hours=random.randint(9, 10))
            ip = random.choice(ips[:40])
            dev = random.choice(devices)
            acc = random.choice(accounts)
            for _ in range(random.randint(15, 25)):
                add_event(t, 'TRANSACTION', u, ip, dev, acc, False, {'amount': benford_amount(), 'type': 'PAYMENT'})
                t += timedelta(minutes=random.randint(5, 30))

    for _ in range(40000):
        t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
        u = random.choice(users)
        ip = random.choice(ips)
        dev = random.choice(devices)
        acc = random.choice(accounts)
        
        choice = random.random()
        if choice < 0.4:
            add_event(t, 'NETWORK', u, ip, dev, acc, False, {'is_encrypted': True, 'is_web_port': True, 'flow_duration': random.uniform(0.1, 10)})
        elif choice < 0.7:
            add_event(t, 'AUTHENTICATION', u, ip, dev, acc, False, {'success': True, 'is_new_device': False})
        else:
            add_event(t, 'TRANSACTION', u, ip, dev, acc, False, {'amount': benford_amount(), 'type': 'PAYMENT'})

    print("Generating Attack Scenarios / Typologies...")
    
    def generate_structuring():
        for _ in range(30):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            u = random.choice(users)
            ip = random.choice(ips)
            dev = random.choice(devices)
            acc = random.choice(accounts)
            
            for _ in range(random.randint(4, 8)):
                add_event(t, 'TRANSACTION', u, ip, dev, acc, True, {'amount': random.uniform(9000, 9900), 'type': 'TRANSFER'})
                t += timedelta(minutes=random.randint(5, 30))
                
    generate_structuring()

    def generate_layering():
        for _ in range(25):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            u = random.choice(users)
            ip = random.choice(ips)
            dev = random.choice(devices)
            
            chain_accounts = random.sample(accounts, 4)
            amount = round(np.random.lognormal(mean=10.0, sigma=1.0), 2)
            
            for i in range(3):
                add_event(t, 'TRANSACTION', u, ip, dev, chain_accounts[i], True, {'amount': amount, 'type': 'TRANSFER', 'nameDest': chain_accounts[i+1]})
                t += timedelta(minutes=random.randint(1, 5))
                amount = round(amount * random.uniform(0.95, 0.99), 2)

    generate_layering()

    def generate_mule():
        for _ in range(20):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            mule_acc = random.choice(accounts)
            mule_u = random.choice(users)
            dev = random.choice(devices)
            ip = random.choice(ips)
            
            total_amount = 0
            for _ in range(random.randint(10, 20)):
                amt = benford_amount() + 1000.0
                total_amount += amt
                add_event(t, 'TRANSACTION', mule_u, ip, dev, mule_acc, True, {'amount': round(amt, 2), 'type': 'TRANSFER', 'direction': 'INBOUND'})
                t += timedelta(hours=random.randint(1, 5))
            
            add_event(t, 'TRANSACTION', mule_u, ip, dev, mule_acc, True, {'amount': round(total_amount * 0.95, 2), 'type': 'CASH_OUT'})

    generate_mule()

    def generate_ato_cashout():
        for _ in range(50):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            u = random.choice(users)
            ip = "198.51.100." + str(random.randint(1, 255))
            dev = "HACKDEV" + str(random.randint(1,100))
            acc = random.choice(accounts)
            
            add_event(t, 'NETWORK', u, ip, dev, acc, True, {'is_encrypted': False, 'is_web_port': True, 'flow_duration': 45})
            t += timedelta(minutes=random.randint(1, 5))
            for _ in range(3):
                add_event(t, 'AUTHENTICATION', u, ip, dev, acc, True, {'success': False})
                t += timedelta(seconds=random.randint(10, 30))
            
            add_event(t, 'AUTHENTICATION', u, ip, dev, acc, True, {'success': True, 'is_new_device': True})
            t += timedelta(minutes=random.randint(2, 5))
            add_event(t, 'BENEFICIARY', u, ip, dev, acc, True, {'action': 'created'})
            t += timedelta(minutes=random.randint(5, 15))
            add_event(t, 'TRANSACTION', u, ip, dev, acc, True, {'amount': round(np.random.lognormal(mean=10.0, sigma=1.0), 2), 'type': 'TRANSFER'})

    generate_ato_cashout()

    def generate_synthetic_identity():
        for _ in range(15):
            t = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
            u = f"SYNTH_U_{random.randint(1000, 9999)}"
            acc = f"SYNTH_ACC_{random.randint(1000, 9999)}"
            ip = random.choice(ips)
            dev = str(uuid.uuid4())[:8]
            
            add_event(t, 'ACCOUNT', u, ip, dev, acc, True, {'action': 'created'})
            t += timedelta(days=random.randint(1, 3))
            
            for _ in range(random.randint(3, 6)):
                add_event(t, 'TRANSACTION', u, ip, dev, acc, True, {'amount': round(np.random.lognormal(mean=9.0, sigma=1.0), 2), 'type': 'TRANSFER'})
                t += timedelta(hours=random.randint(1, 10))

    generate_synthetic_identity()

    events.sort(key=lambda x: datetime.fromisoformat(x['timestamp'].replace('Z', '+00:00')))
    return events

if __name__ == '__main__':
    events = generate_training_dataset()
    print(f"Generated {len(events)} total events.")
    print(f"Attack events: {sum(1 for e in events if e['is_attack'])}")
    
    os.makedirs('data', exist_ok=True)
    with open('data/events.jsonl', 'w') as f:
        for ev in events:
            f.write(json.dumps(ev) + '\n')
    print("Saved to data/events.jsonl")
