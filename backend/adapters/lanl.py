import os
import csv
from datetime import datetime, timedelta
import uuid

def process_lanl_auth(file_path: str, base_time: datetime, limit: int = None):
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        count = 0
        for row in reader:
            if limit and count >= limit:
                break
            if len(row) < 9:
                continue
            
            time_offset_seconds = int(row[0])
            src_user = row[1]
            dst_user = row[2]
            src_comp = row[3]
            dst_comp = row[4]
            auth_type = row[5]
            logon_type = row[6]
            auth_orientation = row[7]
            success = row[8] == 'Success'

            event = {
                "event_id": str(uuid.uuid4()),
                "timestamp": (base_time + timedelta(seconds=time_offset_seconds)).isoformat(),
                "event_type": "AUTHENTICATION",
                "source": "lanl-auth",
                "schema_version": "1.0",
                "user_id": src_user if src_user != '?' else dst_user,
                "ip_address": src_comp if src_comp != '?' else '0.0.0.0',
                "details": {
                    "destination_user": dst_user,
                    "destination_computer": dst_comp,
                    "auth_type": auth_type,
                    "logon_type": logon_type,
                    "auth_orientation": auth_orientation,
                    "success": success
                },
                "severity": "LOW" if success else "MEDIUM",
                "risk_signal": 0.1 if success else 0.4,
                "is_attack": False,
                "metadata": {
                    "dataset": "LANL-2015"
                }
            }
            yield event
            count += 1

def process_lanl_flows(file_path: str, base_time: datetime, limit: int = None):
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        count = 0
        for row in reader:
            if limit and count >= limit:
                break
            if len(row) < 9:
                continue
                
            time_offset_seconds = int(row[0])
            duration = int(row[1]) if row[1] != '?' else 0
            src_comp = row[2]
            src_port = row[3]
            dst_comp = row[4]
            dst_port = row[5]
            protocol = row[6]
            packets = int(row[7]) if row[7] != '?' else 0
            bytes_cnt = int(row[8]) if row[8] != '?' else 0
            
            event = {
                "event_id": str(uuid.uuid4()),
                "timestamp": (base_time + timedelta(seconds=time_offset_seconds)).isoformat(),
                "event_type": "NETWORK",
                "source": "lanl-flows",
                "schema_version": "1.0",
                "ip_address": src_comp if src_comp != '?' else '0.0.0.0',
                "details": {
                    "duration": duration,
                    "source_port": src_port,
                    "destination_computer": dst_comp,
                    "destination_port": dst_port,
                    "protocol": protocol,
                    "packet_count": packets,
                    "byte_count": bytes_cnt,
                    "is_web_port": dst_port in ['80', '443', '8080']
                },
                "severity": "LOW",
                "risk_signal": 0.1,
                "is_attack": False,
                "metadata": {
                    "dataset": "LANL-2015"
                }
            }
            yield event
            count += 1

def load_lanl_redteam(file_path: str) -> set:
    bad_edges = set()
    if not os.path.exists(file_path):
        return bad_edges
        
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 4:
                continue
            user = row[1]
            src_comp = row[2]
            dst_comp = row[3]
            bad_edges.add((user, src_comp, dst_comp))
            
    return bad_edges

def process_lanl_directory(directory_path: str, base_time: datetime, max_events=1000):
    events = []
    
    auth_file = os.path.join(directory_path, "auth.txt")
    flows_file = os.path.join(directory_path, "flows.txt")
    redteam_file = os.path.join(directory_path, "redteam.txt")
    
    bad_edges = load_lanl_redteam(redteam_file)
    
    if os.path.exists(auth_file):
        for event in process_lanl_auth(auth_file, base_time, limit=max_events//2):
            u = event["user_id"]
            sc = event["ip_address"]
            dc = event["details"]["destination_computer"]
            if (u, sc, dc) in bad_edges:
                event["is_attack"] = True
                event["severity"] = "CRITICAL"
                event["risk_signal"] = 0.99
                event["attack_scenario_id"] = "lanl-redteam"
                
            events.append(event)
            
    if os.path.exists(flows_file):
        for event in process_lanl_flows(flows_file, base_time, limit=max_events//2):
            events.append(event)
            
    events.sort(key=lambda x: x["timestamp"])
    return events[:max_events]
