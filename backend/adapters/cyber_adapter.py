import os
import csv
import glob
from datetime import datetime, timedelta
import uuid

def process_cic_ids2017_directory(directory_path: str, base_time: datetime, max_events=1000):
    """
    Adapter for CIC-IDS2017 dataset that auto-discovers all CSVs in a directory.
    Returns (events, metrics_report)
    """
    events = []
    metrics = {
        "files_found": 0,
        "rows_loaded": 0,
        "rows_rejected": 0,
        "labels_discovered": set(),
        "class_distribution": {"BENIGN": 0, "ATTACK": 0},
        "min_timestamp": None,
        "max_timestamp": None
    }
    
    csv_files = glob.glob(os.path.join(directory_path, "*.csv"))
    metrics["files_found"] = len(csv_files)
    
    if not csv_files:
        print(f"Warning: No CSV datasets found in {directory_path}")
        return events, metrics
        
    for file_path in csv_files:
        print(f"Parsing {os.path.basename(file_path)}...")
        try:
            with open(file_path, mode='r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if len(events) >= max_events:
                        break
                        
                    row = {k.strip(): v for k, v in row.items()}
                    label = row.get('Label', 'BENIGN')
                    metrics["labels_discovered"].add(label)
                    
                    is_attack = label != 'BENIGN'
                    if is_attack:
                        metrics["class_distribution"]["ATTACK"] += 1
                    else:
                        metrics["class_distribution"]["BENIGN"] += 1
                        
                    event_time = base_time + timedelta(hours=len(events))
                    if not metrics["min_timestamp"] or event_time < metrics["min_timestamp"]:
                        metrics["min_timestamp"] = event_time
                    if not metrics["max_timestamp"] or event_time > metrics["max_timestamp"]:
                        metrics["max_timestamp"] = event_time
                        
                    event = {
                        "event_id": str(uuid.uuid4()),
                        "timestamp": event_time.isoformat(),
                        "event_type": "NETWORK",
                        "source": "cic-ids2017",
                        "schema_version": "1.0",
                        "ip_address": row.get('Source IP', '0.0.0.0'),
                        "details": {
                            "destination_ip": row.get('Destination IP', '0.0.0.0'),
                            "destination_port": int(row.get('Destination Port', 80)) if row.get('Destination Port', '').isdigit() else 80,
                            "protocol": int(row.get('Protocol', 6)) if row.get('Protocol', '').isdigit() else 6,
                            "flow_duration": int(row.get('Flow Duration', 0)) if row.get('Flow Duration', '').isdigit() else 0,
                            "label": label,
                            "is_encrypted": int(row.get('Protocol', 6)) in [443, 8443, 22] if row.get('Protocol', '').isdigit() else False,
                            "is_web_port": int(row.get('Destination Port', 80)) in [80, 443, 8080] if row.get('Destination Port', '').isdigit() else False
                        },
                        "severity": "HIGH" if is_attack else "LOW",
                        "risk_signal": 0.9 if is_attack else 0.1,
                        "is_attack": is_attack,
                        "attack_scenario_id": label if is_attack else None,
                        "metadata": {
                            "dataset": "CIC-IDS2017",
                            "source_file": os.path.basename(file_path)
                        }
                    }
                    events.append(event)
                    metrics["rows_loaded"] += 1
                    
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            
    return events, metrics
