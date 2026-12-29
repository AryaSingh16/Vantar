import os
import json
import joblib
import logging
import numpy as np
import pandas as pd
import lightgbm as lgb
import shap
from datetime import datetime
from typing import Dict, Any
from sklearn.metrics import roc_auc_score, average_precision_score, precision_score, recall_score, f1_score, confusion_matrix

from app.config import get_settings
from app.ml.features import extract_features

logger = logging.getLogger(__name__)

class FusionMLPipeline:
    def __init__(self):
        self.settings = get_settings()
        self.model_dir = self.settings.ML_MODEL_PATH
        os.makedirs(self.model_dir, exist_ok=True)
        self.models = {}
        self.explainers = {}
        self.metadata = {}
        
        self.feature_sets = {
            "financial": ['f_is_tx', 'f_amount', 'f_is_transfer', 'f_is_cashout'],
            "cyber": ['c_is_network', 'c_is_encrypted', 'c_is_web_port', 'c_flow_duration'],
            "identity": ['i_is_auth', 'i_is_failed', 'i_is_new_device'],
            "fusion": [
                'c_is_network', 'c_is_encrypted', 'c_is_web_port', 'c_flow_duration',
                'i_is_auth', 'i_is_failed', 'i_is_new_device',
                'f_is_tx', 'f_amount', 'f_is_transfer', 'f_is_cashout',
                'vel_events_1h', 'vel_auth_fails_1h', 'cross_cyber_anomalies_1h', 
                'cross_time_since_last_cyber', 'cross_time_since_last_auth_fail'
            ]
        }

    def _temporal_split(self, df: pd.DataFrame, target_col: str):
        """Strict chronological split to prevent temporal and entity leakage."""
        df = df.sort_values('timestamp').reset_index(drop=True)
        n = len(df)
        train_idx = int(n * 0.6)
        val_idx = int(n * 0.8)
        
        train_df = df.iloc[:train_idx]
        val_df = df.iloc[train_idx:val_idx]
        test_df = df.iloc[val_idx:]
        
        return train_df, val_df, test_df

    def train_models(self, events: list) -> Dict[str, Any]:
        """Trains Fin, Cyber, Id, and Fusion models using strict temporal splits."""
        logger.info(f"Extracting features for {len(events)} events...")
        
        # Build features with simulated history (chronological pass)
        # To simulate Kafka streaming state, we use a rolling entity window
        events = sorted(events, key=lambda x: x['timestamp'])
        entity_history = {}
        dataset = []
        
        for ev in events:
            # Anchor entity (IP or User)
            anchor = ev.get('user_id') or ev.get('ip_address') or 'UNKNOWN'
            history = entity_history.get(anchor, [])
            
            features = extract_features(ev, history)
            features['is_attack'] = int(ev.get('is_attack', False))
            features['timestamp'] = ev.get('timestamp')
            
            dataset.append(features)
            
            # Update history (keep last 50 events per entity to bound memory)
            history.append(ev)
            entity_history[anchor] = history[-50:]
            
        df = pd.DataFrame(dataset)
        
        if len(df) < 100 or df['is_attack'].sum() < 5:
            logger.warning("Insufficient data or positive labels for training.")
            return {}

        train_df, val_df, test_df = self._temporal_split(df, 'is_attack')
        
        logger.info(f"Temporal Split -> Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}")
        logger.info(f"Positives -> Train: {train_df['is_attack'].sum()}, Val: {val_df['is_attack'].sum()}, Test: {test_df['is_attack'].sum()}")
        
        # Calculate scale_pos_weight on Train set only to handle imbalance safely
        num_neg = (train_df['is_attack'] == 0).sum()
        num_pos = (train_df['is_attack'] == 1).sum()
        scale_pos_weight = num_neg / num_pos if num_pos > 0 else 1.0

        results = {}
        for name, cols in self.feature_sets.items():
            logger.info(f"Training {name.upper()} model...")
            
            X_train, y_train = train_df[cols], train_df['is_attack']
            X_val, y_val = val_df[cols], val_df['is_attack']
            X_test, y_test = test_df[cols], test_df['is_attack']
            
            # Use LightGBM with early stopping on validation set
            model = lgb.LGBMClassifier(
                n_estimators=200,
                learning_rate=0.05,
                num_leaves=31,
                max_depth=5,
                scale_pos_weight=scale_pos_weight,
                random_state=42
            )
            
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                callbacks=[lgb.early_stopping(stopping_rounds=20, verbose=False)]
            )
            
            # Evaluate strictly on the untouched Test set
            preds = model.predict_proba(X_test)[:, 1]
            y_pred = (preds > 0.5).astype(int)
            
            metrics = {
                "roc_auc": float(roc_auc_score(y_test, preds)) if len(np.unique(y_test)) > 1 else 0.0,
                "pr_auc": float(average_precision_score(y_test, preds)) if len(np.unique(y_test)) > 1 else 0.0,
                "precision": float(precision_score(y_test, y_pred, zero_division=0)),
                "recall": float(recall_score(y_test, y_pred, zero_division=0)),
                "f1": float(f1_score(y_test, y_pred, zero_division=0))
            }
            
            self.models[name] = model
            joblib.dump(model, os.path.join(self.model_dir, f"{name}_v1.joblib"))
            
            if name == "fusion":
                thresholds = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
                t_metrics = []
                for t in thresholds:
                    t_pred = (preds > t).astype(int)
                    t_metrics.append({
                        "threshold": t,
                        "precision": float(precision_score(y_test, t_pred, zero_division=0)),
                        "recall": float(recall_score(y_test, t_pred, zero_division=0)),
                        "f1": float(f1_score(y_test, t_pred, zero_division=0))
                    })
                metrics["threshold_metrics"] = t_metrics
                
            results[name] = metrics
            
            # Save Metadata for Registry
            self.metadata[name] = {
                "version": "v1",
                "trained_at": datetime.utcnow().isoformat(),
                "metrics": metrics,
                "features": cols,
                "hyperparameters": model.get_params()
            }
            with open(os.path.join(self.model_dir, f"{name}_metadata.json"), "w") as f:
                json.dump(self.metadata[name], f, indent=2)

        return results

    def load_models(self):
        """Loads models and initializes SHAP explainers."""
        for name in self.feature_sets.keys():
            model_path = os.path.join(self.model_dir, f"{name}_v1.joblib")
            if os.path.exists(model_path):
                self.models[name] = joblib.load(model_path)
                self.explainers[name] = shap.TreeExplainer(self.models[name])
                logger.info(f"Loaded {name} model v1")

    def predict(self, event: dict, recent_events: list) -> Dict[str, Any]:
        """Live inference path. Uses the exact same feature extractor as training."""
        if not self.models:
            self.load_models()
            
        if not self.models.get("fusion"):
            return {"score": 0.0, "contributors": [], "status": "MODEL_UNAVAILABLE"}
            
        features = extract_features(event, recent_events)
        df = pd.DataFrame([features])
        
        # Predict using Fusion model
        fusion_model = self.models["fusion"]
        fusion_features = self.feature_sets["fusion"]
        X = df[fusion_features]
        
        prob = float(fusion_model.predict_proba(X)[0, 1])
        
        # Genuine SHAP Explanation
        explainer = self.explainers["fusion"]
        shap_values = explainer.shap_values(X)
        if isinstance(shap_values, list):
            shap_values = shap_values[1] # For binary clf in some lgb versions
            
        contributions = dict(zip(fusion_features, shap_values[0]))
        
        # Sort and format top contributors for the UI
        top_features = sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True)[:4]
        ui_contributors = []
        for feat, val in top_features:
            if abs(val) > 0.05: # Only show meaningful signals
                ui_contributors.append({
                    "signal_name": feat,
                    "contribution": float(val),
                    "description": f"SHAP value for {feat}: {features[feat]}"
                })
                
        return {
            "score": prob,
            "contributors": ui_contributors,
            "status": "SUCCESS",
            "model_version": "fusion_v1"
        }

ml_pipeline = FusionMLPipeline()
