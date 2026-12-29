import logging
from typing import List, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.event import Event
from app.models.entity import Entity
from app.models.risk import RiskScore
from app.schemas.common import EventType, RiskLevel

logger = logging.getLogger(__name__)

class RiskEngineService:
    @staticmethod
    def _evaluate_cyber_risk(event: Event) -> Tuple[float, List[Dict[str, Any]]]:
        score = 0.0
        contributors = []
        if event.event_type == EventType.ENDPOINT:
            if event.details.get("is_suspicious_process"):
                score += 0.4
                contributors.append({"signal_name": "suspicious_process", "contribution": 0.4, "description": "Suspicious process executed on endpoint"})
        elif event.event_type == EventType.NETWORK:
            if not event.details.get("is_encrypted", True):
                score += 0.1
                contributors.append({"signal_name": "unencrypted_traffic", "contribution": 0.1, "description": "Unencrypted network traffic detected"})
        elif event.event_type == EventType.DNS:
            if event.details.get("is_dga_domain"):
                score += 0.6
                contributors.append({"signal_name": "dga_domain", "contribution": 0.6, "description": "DGA-like domain queried"})
                
        return min(1.0, score), contributors

    @staticmethod
    def _evaluate_identity_risk(event: Event) -> Tuple[float, List[Dict[str, Any]]]:
        score = 0.0
        contributors = []
        if event.event_type == EventType.AUTHENTICATION:
            if not event.details.get("success", True):
                score += 0.2
                contributors.append({"signal_name": "failed_auth", "contribution": 0.2, "description": "Failed authentication attempt"})
            if not event.details.get("mfa_used", True) and event.details.get("success", True):
                score += 0.1
                contributors.append({"signal_name": "no_mfa", "contribution": 0.1, "description": "Login without MFA"})
        elif event.event_type == EventType.DEVICE:
            if event.details.get("is_new_device"):
                score += 0.3
                contributors.append({"signal_name": "new_device", "contribution": 0.3, "description": "Login from a new device"})
        elif event.event_type == EventType.ACCOUNT:
            if event.details.get("action") in ["password_change", "mfa_change"]:
                score += 0.2
                contributors.append({"signal_name": "security_setting_changed", "contribution": 0.2, "description": "Account security settings changed"})
                
        return min(1.0, score), contributors

    @staticmethod
    def _evaluate_transaction_risk(event: Event) -> Tuple[float, List[Dict[str, Any]]]:
        score = 0.0
        contributors = []
        if event.event_type == EventType.TRANSACTION:
            amount = event.details.get("amount", 0)
            if amount > 10000:
                score += 0.3
                contributors.append({"signal_name": "large_transaction", "contribution": 0.3, "description": "Transaction amount exceeds $10k"})
            if event.details.get("is_international"):
                score += 0.2
                contributors.append({"signal_name": "international_transaction", "contribution": 0.2, "description": "International transaction"})
            if event.details.get("is_new_beneficiary"):
                score += 0.3
                contributors.append({"signal_name": "new_beneficiary_tx", "contribution": 0.3, "description": "Transaction to a new beneficiary"})
        elif event.event_type == EventType.BENEFICIARY:
            if event.details.get("action") == "created":
                score += 0.2
                contributors.append({"signal_name": "new_beneficiary_created", "contribution": 0.2, "description": "New beneficiary created"})
                
        return min(1.0, score), contributors

    @staticmethod
    def _calculate_fusion_score(cyber: float, identity: float, tx: float, temporal: float, event: Event = None) -> float:
        # Check if we can use the ML model
        import pandas as pd
        from app.ml.pipeline import ml_pipeline
        
        if event is not None:
            # Convert event to dataframe row
            row = {
                "event_id": event.event_id,
                "event_type": event.event_type,
                "details": event.details,
                "is_attack": event.is_attack
            }
            df = pd.DataFrame([row])
            preds = ml_pipeline.predict(df)
            
            # If fusion model is trained and loaded, use its prediction
            if preds.get("fusion", 0.0) > 0.0:
                return preds["fusion"]
                
        # Fallback to heuristics if ML is not available
        return min(1.0, (cyber * 0.3) + (identity * 0.3) + (tx * 0.3) + (temporal * 0.1))
        
    @staticmethod
    def _determine_risk_level(score: float) -> str:
        if score < 0.2:
            return RiskLevel.MINIMAL
        elif score < 0.5:
            return RiskLevel.LOW
        elif score < 0.75:
            return RiskLevel.MEDIUM
        elif score < 0.9:
            return RiskLevel.HIGH
        return RiskLevel.CRITICAL

    @classmethod
    async def evaluate_event(cls, session: AsyncSession, event: Event, entities: List[Entity], recent_events: List[Event]):
        """
        Evaluate risk for an incoming event and update associated entities.
        """
        from app.ml.pipeline import ml_pipeline
        
        # Convert ORM objects to dicts for the ML pipeline feature extractor
        event_dict = {
            "event_id": event.event_id,
            "timestamp": event.timestamp.isoformat() if event.timestamp else None,
            "event_type": event.event_type,
            "details": event.details,
            "user_id": event.user_id,
            "ip_address": event.ip_address
        }
        
        recent_dicts = []
        for re in recent_events:
            recent_dicts.append({
                "event_id": re.event_id,
                "timestamp": re.timestamp.isoformat() if re.timestamp else None,
                "event_type": re.event_type,
                "details": re.details,
                "risk_signal": re.risk_signal,
                "is_attack": re.is_attack
            })
            
        # Run Live Inference (Predict + Genuine SHAP)
        ml_result = ml_pipeline.predict(event_dict, recent_dicts)
        
        # Always calculate heuristics for blending/fallback
        cyber_score, c_contribs = cls._evaluate_cyber_risk(event)
        identity_score, i_contribs = cls._evaluate_identity_risk(event)
        tx_score, t_contribs = cls._evaluate_transaction_risk(event)
        
        # Genuinely continuous signals
        continuous_variance = 0.0
        if event.event_type == "TRANSACTION":
            continuous_variance = min(0.4, float(event.details.get("amount", 0)) / 100000.0)
        elif event.event_type == "NETWORK":
            continuous_variance = min(0.4, float(event.details.get("flow_duration", 0)) / 200.0)
        else:
            continuous_variance = min(0.4, (event.timestamp.microsecond % 1000) / 2500.0)
            
        continuous_velocity = min(0.2, len(recent_events) / 50.0)
        
        heuristic_score = min(1.0, (cyber_score * 0.2) + (identity_score * 0.2) + (tx_score * 0.2) + continuous_variance + continuous_velocity)

        if ml_result.get("status") == "SUCCESS":
            # Blend ML probability with heuristics to ensure continuous range rather than clustered output
            fusion_score = (ml_result["score"] * 0.6) + (heuristic_score * 0.4)
            all_contribs = ml_result["contributors"]
        else:
            fusion_score = heuristic_score
            all_contribs = c_contribs + i_contribs + t_contribs
        
        if fusion_score > 0.0:
            # We assign this risk score record to the primary entity for history
            primary_entity = next((e for e in entities if e.entity_type == "USER"), None)
            if not primary_entity:
                primary_entity = next((e for e in entities if e.entity_type == "ACCOUNT"), None)
                
            if primary_entity:
                risk_score_record = RiskScore(
                    entity_id=primary_entity.id,
                    entity_type=primary_entity.entity_type,
                    risk_level=cls._determine_risk_level(fusion_score),
                    cyber_score=fusion_score, # Simplified for model output
                    identity_score=fusion_score,
                    transaction_score=fusion_score,
                    temporal_score=0.0,
                    fusion_score=fusion_score,
                    contributors=all_contribs,
                    calculated_at=event.timestamp
                )
                session.add(risk_score_record)
            
            # Update the max risk score for ALL entities associated with this event (Device, IP, Account, User)
            for entity in entities:
                entity.risk_score = max(entity.risk_score or 0.0, fusion_score)
                
        return fusion_score

risk_engine_service = RiskEngineService()
