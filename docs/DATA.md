# Data Strategy

## Synthetic Data Generator
Vantar includes a highly configurable deterministic event generator capable of simulating complex, multi-domain attack scenarios.

### Configuration
- `events`: Total number of events to generate.
- `seed`: Random seed for reproducible datasets.
- `anomalous_ratio`: Percentage of events that are part of an attack scenario.

### Scenarios (Ground Truth)
1. **Account Takeover (ATO) & Wire Transfer**: Login from new IP -> Change password -> Transfer funds.
2. **Credential Stuffing**: Multiple failed logins from same IP across different accounts.
3. **Malware & Exfiltration**: Endpoint alert -> Unusual network transfer.
4. **Insider Threat**: Abnormal access hours -> Large data download.
5. **Session Hijacking**: Same session ID used from two distant geographic locations.
6. **MFA Fatigue**: Repeated MFA push notifications followed by success and immediate transaction.
7. **Money Mule Network**: Many small incoming transfers -> One large outgoing transfer.
8. **Dormant Account Activation**: Login after 6+ months -> Immediate high-risk action.

### Labels
Generated events belonging to scenarios are tagged with `is_anomalous=True` and `scenario_id` for supervised ML training.

### Reproducibility
By passing `--seed <int>` to the generator, the exact same timeline of events will be produced.

## Optional Dataset Adapters
Vantar provides adapters to ingest standard academic datasets for evaluation:
- **PaySim**: Mobile money simulator.
- **AMLSim**: Anti-money laundering simulator.
- **LANL**: Cyber security event dataset.
- **CIC-IDS**: Network intrusion dataset.

*Note: These datasets are not included due to size and licensing. See `backend/adapters/README.md` for download links and usage instructions.*

## Data Volume Recommendations
For local development: 50,000 - 100,000 events.
For robust ML training: 1,000,000+ events.
