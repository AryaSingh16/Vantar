# Vantar System Limitations & Operational Boundaries

This document provides a candid, engineering-grade assessment of the architectural and algorithmic limitations of the Vantar prototype.

---

## 1. Prototype Scope & Intended Boundaries

> **Positioning Notice**:  
> Vantar is an open prototype for stopping victim-authorized UPI scam payments before they complete, and for tracing and freezing the money as it moves through mule accounts if they don't get stopped.  
> **Vantar is NOT a replacement for**:
> - Tier-1 core banking fraud engines (e.g., FICO Falcon, NICE Actimize).
> - Central payment switch intelligence (e.g., NPCI UPI central fraud registry, RBI CFR).
> - Enterprise Security Information & Event Management (SIEM) systems (e.g., Splunk ES, Microsoft Sentinel).

---

## 2. Honest Known Limitations

### A. Synthetic Data Exclusivity
- **No Real Production Data**: The entire pipeline has been engineered and validated strictly against synthetic data generated in-memory (`scripts/generate_training_data.py`).
- **Clean Signal Bias**: Synthetic attack scenarios (structuring, layering, mule rings, ATO-to-cashout) generate well-defined, distinct signals. Real-world financial crime operates amidst high ambient noise, adversarial evasion, and missing counterparty telemetry.
- **Inflated Metrics**: Benchmarks such as 0.9648 PR-AUC reflect the predictability of synthetic generators, **not** live field performance.

### B. Algorithmic & Scoring Constraints
- **Fixed Heuristic Fusion Weights**: When falling back to the heuristic risk engine (e.g., when models are reloading or uninitialized), weights are statically hardcoded to `0.6` financial / `0.4` cyber-identity.
- **Fixed Alert Generation Threshold**: The alert generation boundary is hardcoded to `fusion_score >= 0.30`. While achieving 100% recall on the synthetic test set, it yields a 1.70% false positive rate (~17 false alerts per 1,000 benign transactions), which would cause extreme analyst queue saturation in high-volume production switches without dynamic calibration.
- **Temporal Correlation Horizon**: Attack chains correlate events within a rolling 2-hour window and 50-event entity history. Patient adversaries executing "slow and low" structuring across days or weeks will fall outside the active correlation memory.

### C. Cryptographic & Transport Boundaries
- **Self-Signed Development TLS**: The default Traefik setup utilizes locally generated self-signed certificates (`scripts/gen_dev_certs.sh`). In production, integration with enterprise PKI or Let's Encrypt / automated ACME management is mandatory.
- **In-Process Lockout Tracking**: Authentication lockout is tracked in-memory per API worker instance. In a horizontally auto-scaled multi-replica deployment, rate limiting must be backed by a centralized Redis cluster or Postgres state.

### D. Simulated Infrastructure & Components
- **Single-Node Kafka (KRaft)**: The Docker Compose configuration runs a single broker without replication partitions, active controller quorums, or multi-zone failover.
- **Simulated Agent Insights**: Agentic investigations generate deterministic structured summaries rather than live non-deterministic multi-agent consensus chains.
- **No Direct Core Banking / NPCI Protocol Connectors**: Vantar ingests normalized JSON over REST/Kafka. It does not provide ISO 8583, ISO 20022, or UPI XML protocol translation adapters.
