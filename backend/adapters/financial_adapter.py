import csv
from datetime import datetime, timedelta
import uuid

def process_paysim(file_path: str, base_time: datetime, ip_mapping: dict):
    """
    Adapter for PaySim financial dataset.
    Maps step, type, amount, nameOrig, nameDest, isFraud -> Canonical Event Schema.
    Requires an `ip_mapping` dict to synthesize the cross-domain linkage:
    { "nameOrig_C123": "192.168.1.5" }
    """
    events = []
    try:
        with open(file_path, mode='r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if i >= 1000:  # Limit for local execution
                    break
                    
                is_fraud = row.get('isFraud', '0') == '1'
                # Distribute events evenly to simulate continuous stream (1 hour apart)
                event_time = base_time + timedelta(hours=i, minutes=i%60)
                
                account_id = row.get('nameOrig', 'UNKNOWN')
                ip_address = ip_mapping.get(account_id, 'UNKNOWN_IP')
                
                event = {
                    "event_id": str(uuid.uuid4()),
                    "timestamp": event_time.isoformat(),
                    "event_type": "TRANSACTION",
                    "source": "paysim",
                    "schema_version": "1.0",
                    "account_id": account_id,
                    "ip_address": ip_address,  # Synthetic linkage
                    "details": {
                        "transaction_type": row.get('type'),
                        "amount": float(row.get('amount', 0)),
                        "beneficiary_id": row.get('nameDest'),
                        "old_balance": float(row.get('oldbalanceOrg', 0)),
                        "new_balance": float(row.get('newbalanceOrig', 0))
                    },
                    "severity": "CRITICAL" if is_fraud else "LOW",
                    "risk_signal": 0.95 if is_fraud else 0.05,
                    "is_attack": is_fraud,
                    "metadata": {
                        "dataset": "PaySim",
                        "synthetic_linkage": True
                    }
                }
                events.append(event)
    except FileNotFoundError:
        print(f"Warning: Dataset file not found at {file_path}")
        
    return events
