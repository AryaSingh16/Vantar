# Vantar

> **"Vantar is an open prototype for stopping victim-authorized UPI scam payments before they complete, and for tracing and freezing the money as it moves through mule accounts if they don't get stopped."**

Vantar is an open research and engineering prototype combining FastAPI, Apache Kafka (KRaft), PostgreSQL, LightGBM with TreeSHAP explainability, and a React-based analyst workbench. It correlates pre-transaction cyber and identity telemetry with real-time financial execution to flag scam victims before authorization and follow illicit fund flows across mule account layers.

---

## What Vantar is NOT

To maintain absolute credibility with bank fraud leaders, financial regulators, and SOC engineers:

* **Vantar is NOT a replacement for Tier-1 core fraud engines** (such as FICO Falcon, NICE Actimize, or SAS Fraud Management). It is designed as an edge correlation prototype.
* **Vantar is NOT a central switch or regulatory clearing utility** (such as NPCI UPI Central Fraud Registry or RBI CFR).
* **Vantar is NOT an enterprise SIEM** (such as Splunk ES, Microsoft Sentinel, or IBM QRadar).
* **Baseline Typologies**: Preserved and actively benchmarked: structuring, layering, mule rings, synthetic identity, and ATO-to-cashout.

---

## 1. Quantitative Benchmark Results (EVALUATION.md)

All benchmarks are measured using `backend/scripts/evaluate.py` on a fixed random seed (`SYNTHETIC_SEED=42`) using a strict **60% Train / 20% Validation / 20% Test** chronological split:

> **IMPORTANT**: All benchmark data is generated via deterministic synthetic generators. These metrics demonstrate feature engineering and pipeline dynamics on synthetic typologies, **NOT** production field performance.

| Metric | Measured Value (Test Set) | Operational Context |
| :--- | :--- | :--- |
| **Test Set Stream Volume** | 10,900 events | 20% held-out chronological stream. |
| **Attack Prevalence (Class Imbalance)** | 302 events (2.77%) | Low-prevalence realistic attack ratio. |
| **PR-AUC (Average Precision)** | **0.9648** | Precision-Recall curve area. |
| **ROC-AUC** | **0.9991** | High separation on synthetic typologies. |
| **Recall @ 0.1% FPR (0.001)** | **84.11%** | Catches 84.1% of scams at 1 false positive per 1,000 benign transfers. |
| **Recall @ 1.0% FPR (0.010)** | **97.68%** | Catches 97.7% of scams at 1% false positive rate. |
| **Default Pipeline Threshold** | `0.30` | Operational boundary triggering alert dispatch. |
| **Precision at Operating Point** | `62.66%` | ~37.3% synthetic false alarm rate. |
| **Recall at Operating Point** | `100.00%` | Complete capture of synthetic scenarios. |
| **False Positive Rate at Operating Point**| `1.70%` | Baseline false alarm rate. |

---

## 2. Security & Defense-in-Depth Architecture

* **Zero Hardcoded Secrets**: No credentials exist in source code or documentation. Passwords are set via `.env` or cryptographically generated and printed once on first initialization.
* **Ephemeral TLS**: Automated local certificate generator (`scripts/gen_dev_certs.sh`) creates self-signed TLS certificates for Traefik on first run. Certs are excluded from version control.
* **Authentication Lockout**: In-process tracking prevents brute-force attacks on `/login` and `/token` (5 failed attempts within 5 minutes locks out the IP/user for 15 minutes).
* **JWT Lifecycle & Immediate Revocation**: Access tokens use shortened lifetimes (15 minutes), unique `jti` claim IDs, a PostgreSQL `revoked_tokens` table, and a dedicated `POST /api/v1/auth/logout` revocation route.
* **Cryptographic Audit Hash Chaining**: Every administrative action, authentication attempt, alert status change, and analyst verdict is hash-chained (`prev_hash` + SHA-256 payload hash). Chain integrity is verifiable on demand via `GET /api/v1/audit/verify`.
* **Field-Level PII Encryption (MultiFernet)**: User email addresses are encrypted at rest using `cryptography.fernet.MultiFernet`, enabling zero-downtime key rotation (see `docs/KEY_ROTATION.md`).
* **Strict Schema Enforcement**: Ingestion endpoints reject unexpected JSON payload attributes via Pydantic `extra="forbid"` and enforce a 1MB payload ceiling. The WAF middleware provides regex defense-in-depth while parameterized ORM queries prevent SQL injection.

---

## 3. Quickstart Runbook

### Prerequisites
- Docker Engine 24+ & Docker Compose v2+
- OpenSSL / Bash

### 1. Clone & Configure Environment
```bash
cp .env.example .env
# Edit .env to supply custom JWT_SECRET_KEY, or leave blank to use defaults
```

### 2. Generate Local TLS Certificates
```bash
bash scripts/gen_dev_certs.sh
```

### 3. Build & Launch Microservices
```bash
docker compose up -d --build
```

### 4. Seed Initial Users & Demo Data
```bash
# Seed initial users (admin / analyst) - secure passwords printed once to terminal:
docker compose exec api python -m scripts.seed_users

# Seed deterministic cross-domain scam scenario:
docker compose exec api python -m scripts.seed_demo
```

### 5. Access the Platform
- **Analyst Workbench**: [https://localhost](https://localhost) (Accept self-signed dev certificate)
- **API Swagger Documentation**: [https://localhost/docs](https://localhost/docs)
- **Readiness Health Check**: `curl -k https://localhost/api/v1/health/ready`
- **Prometheus Metrics**: `curl -k https://localhost/api/v1/health/metrics`

---

## 4. Microservices Topology

```mermaid
graph TD
    Client[Browser / API Client] -->|HTTPS 443| Traefik[Traefik v2 TLS Proxy]
    Traefik -->|PathPrefix /| Frontend[React / Vite Workbench]
    Traefik -->|PathPrefix /api/| API[FastAPI Ingestion & REST API]
    
    Generator[Synthetic Stream Generator] -->|POST /api/v1/events/ingest| API
    API -->|Queue / Produce| Kafka[(Apache Kafka 3.7 KRaft)]
    
    Kafka -->|vantar.events.normalized| Worker[Python Event Worker]
    Worker -->|Failed retries > 3| DLQ[(vantar.events.dlq)]
    
    Worker -->|Entity Resolution & Risk Scoring| Postgres[(PostgreSQL 15)]
    API -->|Read Cases & Query State| Postgres
```

---

## 5. Development & Testing Commands

```bash
# Run backend test suite
pytest backend/tests

# Run standalone model evaluation
python backend/scripts/evaluate.py

# Run database migrations
docker compose exec api alembic upgrade head

# Verify cryptographic audit log integrity
curl -k -H "Authorization: Bearer <TOKEN>" https://localhost/api/v1/audit/verify
```
