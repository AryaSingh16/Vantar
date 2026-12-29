# Vantar Model Cards & Risk Governance

This document establishes the Model Risk Management (MRM) documentation for models deployed within the Vantar prototype, aligned with OCC 2011-12 / SR 11-7 standards for financial crime models.

---

## 1. Fusion Risk Model (`fusion_v1`)

### Purpose
The primary purpose of the Fusion Risk Model is to compute an early risk score for victim-authorized payment transactions (specifically simulated UPI scam payments) and subsequent fund transfers by correlating preceding cyber anomalies, identity events, and rapid cross-account movement across linked entity graphs.

### Intended Use
- **In Scope**:
  - Pre-transaction scoring for simulated UPI scam payments before transfer completion.
  - Identification of downstream mule account transfers (structuring, layering, fast ATO cash-out).
  - Providing feature attribution explanations (SHAP TreeExplainer) to tier-1 SOC and fraud operations analysts.
- **Out of Scope (Explicit Prohibitions)**:
  - Autonomous blocking or freezing of customer accounts without human-in-the-loop analyst review.
  - Direct integration into core bank clearing switches or NPCI central switches without comprehensive real-world model validation.
  - Autonomous credit underwriting, AML regulatory filing (SAR/STR) generation, or consumer credit scoring.

### Data and its Limits
- **Dataset**: Deterministically generated synthetic stream (`backend/scripts/generate_training_data.py`, seed 42) comprising 54,500 total events.
- **Labeling Mechanism**: Ground-truth labels (`is_attack`) are assigned algorithmically during synthetic generator scenario synthesis.
- **Class Balance**: 2.77% positive attack prevalence in the held-out test split (302 positive / 10,598 benign).
- **Data Limitations**:
  - 100% synthetic data. Does not reflect the high entropy, missing data, and unstructured anomalies of live banking environments.
  - No representation of complex real-world fraud schemes such as remote-desktop access (AnyDesk/TeamViewer abuse) beyond simplified telemetry.
  - Zero cross-bank counterparty visibility; assumes single-institution entity resolution.

### Validation Results (Measured on Held-Out Chronological Test Set)
Evaluated on 10,900 held-out events using a strict 60/20/20 chronological split:

| Evaluation Metric | Measured Value | Standard Model Risk Assessment |
| :--- | :--- | :--- |
| **PR-AUC (Average Precision)** | **0.9648** | High precision-recall area under synthetic boundary conditions. |
| **ROC-AUC** | **0.9991** | Near-perfect synthetic separation; synthetic signatures are distinct. |
| **Recall @ 0.1% FPR (0.001)** | **84.11%** | Strong capture under tight false-positive constraints (1:1,000 FP rate). |
| **Recall @ 1.0% FPR (0.010)** | **97.68%** | High capture rate under standard fraud triage tolerance. |
| **Operating Threshold** | `0.30` | Default pipeline threshold for alert dispatch. |
| **Precision at Operating Point** | `62.66%` | Demonstrates analyst queue workload (37.3% synthetic false alarms). |
| **Recall at Operating Point** | `100.00%` | Complete coverage of synthetic scenario variants at this threshold. |
| **F1-Score** | `0.7704` | Solid balance of detection vs precision. |
| **False Positive Rate at Operating Point**| `1.70%` | Baseline false alarm rate on benign synthetic traffic. |

### Limitations
1. **Synthetic Decision Boundaries**: decision boundaries are fitted against generator heuristics and cannot generalize directly to live bank fraud streams without retraining on production data.
2. **Fixed Fusion Weights Fallback**: In heuristic fallback mode, weights are statically fixed to 0.6 financial / 0.4 cyber-identity.
3. **Temporal Horizon Sensitivity**: Relies on a rolling 50-event entity window and 2-hour attack chain correlation. "Low and slow" attacks spanning weeks or months may evade the correlation window.

### Monitoring Plan
1. **Daily Drift Auditing**: Automated daily drift evaluation via `backend/scripts/backtest.py` measuring PR-AUC stability and score distribution drift.
2. **Analyst Feedback Ingestion**: Analyst verdicts (`CONFIRMED_FRAUD`, `LEGITIMATE`, `FALSE_POSITIVE`) stored in `analyst_decisions` table for scheduled model recalibration.
3. **Latency & Queue Telemetry**: Prometheus histogram `vantar_scoring_latency_seconds` monitored to ensure P99 inference remains under 50ms.

### Model Governance & Ownership
- **Model Name**: `fusion_v1` (LightGBM Gradient Boosted Decision Trees + TreeSHAP)
- **Model Class**: Machine Learning Risk Scoring / Fraud Triage Classifier
- **Model Owner**: Vantar Platform Engineering & Financial Crime ML Team
- **Governance Review Cycle**: Quarterly review of operational thresholds and feedback distributions.

---

## 2. Baseline Domain Sub-Models

| Model | Purpose | Features | Key Limitation |
| :--- | :--- | :--- | :--- |
| **Cyber Model** | Flags anomalous network telemetry | `c_is_network`, `c_is_encrypted`, `c_is_web_port`, `c_flow_duration` | High false-positive rate on legitimate VPN or remote administration traffic. |
| **Identity Model** | Detects authentication anomalies | `i_is_auth`, `i_is_failed`, `i_is_new_device` | Cannot distinguish legitimate new device purchase from device spoofing without hardware tokens. |
| **Financial Model** | Flags structuring, layering, and high-value bursts | `f_is_tx`, `f_amount`, `f_is_transfer`, `f_is_cashout` | Over-flags legitimate high-net-worth liquidity shifts and corporate payroll batches. |
