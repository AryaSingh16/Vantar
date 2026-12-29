# Vantar Model Pipeline Evaluation & Benchmarks

> **CRITICAL DISCLAIMER FOR AUDITORS & FRAUD LEADERS**:  
> All data used in this evaluation is **100% synthetic**, generated in-memory via deterministic stochastic simulation scripts (`backend/scripts/generate_training_data.py`).  
> The metrics reported below **demonstrate pipeline mechanics, temporal feature engineering, and scoring dynamics under controlled synthetic typologies**. They do **NOT** represent, predict, or guarantee production accuracy in a live banking, UPI switch, or card network environment.

---

## 1. Evaluation Methodology

- **Random Seed**: `42` (strictly reproducible across all runs via `SYNTHETIC_SEED=42`).
- **Total In-Memory Event Stream**: 54,500 synthetic events (covering benign baseline traffic, mule accounts, structuring, layering, ATO-to-cashout, and synthetic identities).
- **Split Strategy**: Strict chronological **60% Train / 20% Validation / 20% Test** split without shuffling, preventing temporal lookahead leakage and entity-history contamination.
- **Model Architecture**: LightGBM Classifier (`fusion_v1`) trained with early stopping on validation PR-AUC, incorporating rolling 50-event entity history feature extraction.

---

## 2. Quantitative Evaluation Results (Held-Out Test Set)

Evaluated on the final **20% held-out test split (10,900 events)**:

| Metric | Measured Value | Tier-1 Bank / SOC Interpretation |
| :--- | :--- | :--- |
| **Test Set Volume** | 10,900 events | Held-out sequential stream simulating live ingestion. |
| **Attack Prevalence (Class Imbalance)** | 302 events (2.77%) | Realistic low-prevalence malicious event ratio. |
| **PR-AUC (Average Precision)** | **0.9648** | Measures precision-recall tradeoff across all decision thresholds. High score driven by distinct synthetic typology signatures. |
| **ROC-AUC** | **0.9991** | High separation under synthetic rules; real-world obfuscation will degrade this. |
| **Recall @ 0.1% False Positive Rate (FPR = 0.001)** | **84.11%** | At extremely tight bank operational constraints (1 false positive per 1,000 legitimate events), captures 84.1% of synthetic scams. |
| **Recall @ 1.0% False Positive Rate (FPR = 0.010)** | **97.68%** | At 1% false positive tolerance, captures 97.7% of synthetic attacks. |

---

## 3. Operating Point Analysis at Default Threshold (`0.30`)

In Vantar, events exceeding `fusion_score >= 0.30` automatically trigger an `Alert` and initiate case correlation in the analyst workbench:

| Operating Parameter | Value | Operational Implication |
| :--- | :--- | :--- |
| **Operating Threshold** | `0.30` | Default pipeline alert generation boundary. |
| **Recall at Operating Point** | **100.00%** | Zero synthetic attacks missed at this threshold. |
| **Precision at Operating Point** | **62.66%** | Approximately 37.3% of alerts are false alarms at this operating point. |
| **F1-Score** | **0.7704** | Harmonic mean of precision and recall. |
| **False Positive Rate (FPR)** | **1.70%** | Generates ~17 false alerts per 1,000 benign transactions. Acceptable for prototype triage, but requires threshold tuning for high-TPS production switches. |

---

## 4. Reproducing Results

Run the standalone evaluation harness locally:
```bash
python backend/scripts/evaluate.py
```
Or inside the Docker container:
```bash
docker compose exec api python -m scripts.evaluate
```
