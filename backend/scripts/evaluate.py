import os
import sys

# Ensure backend directory is on sys.path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ.setdefault("JWT_SECRET_KEY", "eval-secret-key-32-chars-minimum!!")
from scripts.generate_training_data import generate_training_dataset
from app.ml.pipeline import FusionMLPipeline
import random
import numpy as np
import pandas as pd
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    roc_curve,
    confusion_matrix,
)

def recall_at_fpr(y_true, y_scores, target_fpr):
    fpr, tpr, _ = roc_curve(y_true, y_scores)
    valid_idx = np.where(fpr <= target_fpr)[0]
    if len(valid_idx) == 0:
        return 0.0
    return float(tpr[valid_idx[-1]])

def run_evaluation(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    os.environ["SYNTHETIC_SEED"] = str(seed)

    print("Generating synthetic dataset (seed=42)...")
    events = generate_training_dataset()

    pipeline = FusionMLPipeline()
    results = pipeline.train_models(events)

    df_rows = []
    entity_history = {}
    events = sorted(events, key=lambda x: x['timestamp'])

    from app.ml.features import extract_features
    for ev in events:
        entity_key = ev.get('user_id') or ev.get('ip_address') or ev.get('account_id')
        hist = entity_history.get(entity_key, [])
        feats = extract_features(ev, hist)
        feats['is_attack'] = 1 if ev.get('is_attack') else 0
        feats['timestamp'] = ev['timestamp']
        df_rows.append(feats)

        if entity_key:
            entity_history[entity_key] = (hist + [ev])[-50:]

    df = pd.DataFrame(df_rows).sort_values('timestamp').reset_index(drop=True)
    n = len(df)
    test_df = df.iloc[int(n * 0.8):]

    features = pipeline.feature_sets['fusion']
    X_test = test_df[features]
    y_test = test_df['is_attack'].values

    model = pipeline.models.get('fusion')
    y_scores = model.predict_proba(X_test)[:, 1]

    pr_auc = float(average_precision_score(y_test, y_scores))
    roc_auc = float(roc_auc_score(y_test, y_scores))
    rec_01_fpr = recall_at_fpr(y_test, y_scores, 0.001)
    rec_10_fpr = recall_at_fpr(y_test, y_scores, 0.01)

    DEFAULT_THRESHOLD = 0.30
    y_pred_default = (y_scores >= DEFAULT_THRESHOLD).astype(int)

    prec_default = float(precision_score(y_test, y_pred_default, zero_division=0))
    rec_default = float(recall_score(y_test, y_pred_default, zero_division=0))
    f1_default = float(f1_score(y_test, y_pred_default, zero_division=0))

    tn, fp, fn, tp = confusion_matrix(y_test, y_pred_default).ravel()
    fpr_default = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    print("\n--- TEST SET EVALUATION SUMMARY (Held-Out 20% Chronological Split) ---")
    print(f"Test Set Size:              {len(test_df)} events")
    print(f"Positive Samples (Attacks): {int(np.sum(y_test))} ({np.mean(y_test)*100:.2f}%)")
    print("-" * 50)
    print(f"PR-AUC (Average Precision): {pr_auc:.4f}")
    print(f"ROC-AUC:                    {roc_auc:.4f}")
    print(f"Recall @ 0.1% FPR (0.001):  {rec_01_fpr:.4f} ({rec_01_fpr*100:.2f}%)")
    print(f"Recall @ 1.0% FPR (0.010):  {rec_10_fpr:.4f} ({rec_10_fpr*100:.2f}%)")
    print("-" * 50)
    print(f"Default Operating Threshold: {DEFAULT_THRESHOLD:.2f}")
    print(f"  Precision at {DEFAULT_THRESHOLD:.2f}:          {prec_default:.4f} ({prec_default*100:.2f}%)")
    print(f"  Recall at {DEFAULT_THRESHOLD:.2f}:             {rec_default:.4f} ({rec_default*100:.2f}%)")
    print(f"  F1-Score at {DEFAULT_THRESHOLD:.2f}:           {f1_default:.4f}")
    print(f"  False Positive Rate at {DEFAULT_THRESHOLD:.2f}:    {fpr_default:.4f} ({fpr_default*100:.2f}%)")
    print("=" * 70)

    return {
        "seed": seed,
        "test_events": len(test_df),
        "attack_events": int(np.sum(y_test)),
        "pr_auc": pr_auc,
        "roc_auc": roc_auc,
        "recall_at_01_fpr": rec_01_fpr,
        "recall_at_10_fpr": rec_10_fpr,
        "threshold": DEFAULT_THRESHOLD,
        "precision": prec_default,
        "recall": rec_default,
        "f1": f1_default,
        "fpr": fpr_default,
    }

if __name__ == "__main__":
    run_evaluation()
