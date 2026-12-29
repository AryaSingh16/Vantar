# Machine Learning Architecture

## Research Question
*Does fusing cyber and financial context improve fraud detection over siloed approaches?*

Vantar demonstrates "fusion lift"—the delta in performance (F1-score, Recall) between models trained on singular domains vs. models trained on cross-domain features.

## Feature Engineering
We extract features over time windows (1h, 24h, 7d):

- **Cyber Features**: Failed login count, distinct IP count, anomalous device usage, VPN usage flag.
- **Identity Features**: Age of account, recent password changes, MFA status.
- **Financial Features**: Transaction velocity, average transaction amount, standard deviation of amounts, beneficiary novelty.
- **Fusion Features**: Cyber-to-Financial latency (e.g., time between new device login and large transfer), geographic distance between login IP and transaction IP.

## Model Comparison
Vantar evaluates four paradigms:
1. Cyber-Only Model
2. Financial-Only Model
3. Rule-Based Heuristics
4. **Fusion Model (Champion)**

The primary model is a LightGBM classifier chosen for its speed, handling of tabular data, and native support for missing values.

## Evaluation Metrics
- Precision, Recall, F1-Score (Primary metric)
- ROC-AUC, PR-AUC
- False Positive Rate (critical for analyst fatigue)

## Explainability (SHAP)
Because decision interpretability is critical in security, we compute SHAP (SHapley Additive exPlanations) values for every prediction. These are exposed via the API to show analysts exactly which features contributed to the risk score.

## Drift Detection (Schema Ready / Planned)
Database tables (`drift_reports`, `feature_stats`) exist for storing drift telemetry, though automated Population Stability Index (PSI) calculation is not yet wired into a live scheduled job.

## Champion/Challenger Pattern (Schema Ready / Planned)
The `model_versions` table includes an `is_champion` flag for versioned promotion, though automated shadow-mode evaluation against live traffic is planned rather than active.

## Limitations
Models are currently trained entirely on synthetic data, limiting their real-world applicability without fine-tuning on actual institutional data.
