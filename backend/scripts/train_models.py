import asyncio
import os
import random
import uuid
from datetime import datetime, timedelta

from scripts.generate_training_data import generate_training_dataset
from app.ml.pipeline import ml_pipeline

async def train_all_models():
    print("=== Fusion Bridge Model Training (Synthetic Dataset) ===")
    
    all_events = generate_training_dataset()
    
    print(f"Total Stream Length: {len(all_events)} events.")
    print("Beginning chronologically safe pipeline extraction...")
    
    # 3. Process through ML Pipeline (Temporal-safe, Entity-aware)
    results = ml_pipeline.train_models(all_events)
    
    if results:
        print("\n=======================================================")
        for model_name, mets in results.items():
            print(f"{model_name:<15} | {mets['roc_auc']:<10.4f} | {mets['pr_auc']:<10.4f} | {mets['f1']:<10.4f}")
        print("=======================================================\n")
        
        # Output Precision/Recall at multiple thresholds for Fusion model
        print("FUSION MODEL METRICS BY THRESHOLD:")
        print(f"{'Threshold':<10} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10}")
        print("-" * 50)
        fusion_mets = results.get('fusion', {}).get('threshold_metrics', [])
        for t_met in fusion_mets:
            print(f"{t_met['threshold']:<10.2f} | {t_met['precision']:<10.4f} | {t_met['recall']:<10.4f} | {t_met['f1']:<10.4f}")
        print("=======================================================\n")
        
    print("Models dumped to local registry successfully.")

if __name__ == "__main__":
    asyncio.run(train_all_models())
