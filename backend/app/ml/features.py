import pandas as pd
from datetime import datetime, timedelta

def extract_features(event: dict, history: list) -> dict:
    """
    Stateful Feature Extractor for Fusion Bridge.
    Extracts features from the current event and a window of recent historical events.
    This exact code is used for BOTH training and live inference (preventing train-serving skew).
    """
    f = {}
    
    # 1. Base Event Properties
    ev_type = event.get('event_type', 'UNKNOWN')
    details = event.get('details', {})
    
    # CYBER FEATURES
    f['c_is_network'] = 1 if ev_type == 'NETWORK' else 0
    f['c_is_encrypted'] = 1 if details.get('is_encrypted', False) else 0
    f['c_is_web_port'] = 1 if details.get('is_web_port', False) else 0
    f['c_flow_duration'] = float(details.get('flow_duration', 0))
    
    # IDENTITY FEATURES
    f['i_is_auth'] = 1 if ev_type == 'AUTHENTICATION' else 0
    f['i_is_failed'] = 1 if (ev_type == 'AUTHENTICATION' and not details.get('success', True)) else 0
    f['i_is_new_device'] = 1 if details.get('is_new_device', False) else 0
    
    # FINANCIAL FEATURES
    f['f_is_tx'] = 1 if ev_type == 'TRANSACTION' else 0
    f['f_amount'] = float(details.get('amount', 0.0))
    f['f_is_transfer'] = 1 if details.get('type', '') == 'TRANSFER' else 0
    f['f_is_cashout'] = 1 if details.get('type', '') == 'CASH_OUT' else 0
    
    # 2. Cross-Domain & Temporal Features (Computed from History)
    now = event.get('timestamp')
    if isinstance(now, str):
        now = datetime.fromisoformat(now.replace('Z', '+00:00')).replace(tzinfo=None)
        
    f['vel_events_1h'] = 0
    f['vel_auth_fails_1h'] = 0
    f['cross_cyber_anomalies_1h'] = 0
    f['cross_time_since_last_cyber'] = -1.0
    f['cross_time_since_last_auth_fail'] = -1.0
    
    if history:
        for hist_ev in history:
            hist_time = hist_ev.get('timestamp')
            if isinstance(hist_time, str):
                hist_time = datetime.fromisoformat(hist_time.replace('Z', '+00:00')).replace(tzinfo=None)
                
            dt_seconds = (now - hist_time).total_seconds()
            
            # Only consider events within the last 1 hour
            if 0 <= dt_seconds <= 3600:
                f['vel_events_1h'] += 1
                
                h_type = hist_ev.get('event_type', '')
                h_det = hist_ev.get('details', {})
                
                if h_type == 'AUTHENTICATION' and not h_det.get('success', True):
                    f['vel_auth_fails_1h'] += 1
                    if f['cross_time_since_last_auth_fail'] == -1 or dt_seconds < f['cross_time_since_last_auth_fail']:
                        f['cross_time_since_last_auth_fail'] = dt_seconds
                        
                if h_type == 'NETWORK':
                    if hist_ev.get('risk_signal', 0) > 0.5:
                        f['cross_cyber_anomalies_1h'] += 1
                        if f['cross_time_since_last_cyber'] == -1 or dt_seconds < f['cross_time_since_last_cyber']:
                            f['cross_time_since_last_cyber'] = dt_seconds

    # Fill defaults for temporal features if not found
    if f['cross_time_since_last_cyber'] == -1.0:
        f['cross_time_since_last_cyber'] = 99999.0
    if f['cross_time_since_last_auth_fail'] == -1.0:
        f['cross_time_since_last_auth_fail'] = 99999.0
        
    return f
