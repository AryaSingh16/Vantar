# Changelog - Vantar Polish Pass

All notable improvements, security hardening, reliability upgrades, and documentation alignments implemented during the Polish Pass are recorded below.

---

## [0.2.0-polish] - 2026-11-03

### Step 0: Baseline Stability & Technical Debt Fixes
- **Fixed Attack Chain Summary Bug**: Guarded `e.details` against `NoneType` in `backend/app/services/attack_chain.py` and aligned summary text format with test assertions.
- **Fixed Local Pytest Harness**: Injected default `JWT_SECRET_KEY` in `backend/tests/conftest.py` preventing Pydantic validation crashes when `.env` is absent.
- **Deprecated `datetime.utcnow()`**: Replaced deprecated call with timezone-aware `datetime.now(timezone.utc)` in `health.py`.
- **Fixed Makefile Container Target**: Updated `make demo` to invoke `docker compose exec api ...` (matching compose service name).
- **Added Dockerignore Hygiene**: Added root `.dockerignore` and `frontend/.dockerignore` eliminating 190MB+ of `node_modules` transfer overhead on builds.
- **Deprecated Legacy Stub**: Deprecated and later removed orphaned `scripts/seed.py` in favor of `backend/scripts/seed_demo.py` and `backend/scripts/seed_users.py`.
- **Consistent Naming**: Aligned project titles, log messages, and HTML metadata from "Fusion Bridge" to "Vantar".
- **Baseline Report**: Authored point-in-time status audit `BASELINE.md` (subsequently archived locally under ignored `ongoing/`).

### Step 1: Secrets & Hygiene
- **Removed Committed Credentials & TLS Private Key**: Added `docker/traefik/certs/`, `*.key`, `*.crt`, `*.pem` to `.gitignore`.
- **Automated Dev Cert Generation**: Created `scripts/gen_dev_certs.sh` generating self-signed TLS certificates for Traefik on first run.
- **Secured User Seeding**: Updated `backend/scripts/seed_users.py` and `reset_admin.py` to source passwords from environment variables or generate cryptographically secure random passwords printed once on terminal.
- **Sanitized Documentation & Configurations**: Removed default credentials from `README.md`, `Login.tsx`, and updated `.env.example`.
- **Added Pre-Commit & CI Pipelines**:
  - Created `.pre-commit-config.yaml` (trailing-whitespace, check-yaml, ruff, bandit, gitleaks).
  - Created GitHub Actions CI `.github/workflows/ci.yml` running Ruff, Pytest with coverage, Bandit SAST, pip-audit CVE check, Gitleaks, npm audit, and Trivy container scanning.

### Step 2: Security Upgrades
- **Authentication Lockout & Rate Limiting**: Implemented `LoginLockoutManager` in `backend/app/security/lockout.py` enforcing 15-minute lockout after 5 consecutive failures per user or IP on `/login` and `/token`.
- **JWT Token Revocation & Shortened Lifetime**:
  - Shortened access-token lifetime to 15 minutes.
  - Added unique `jti` claim to all access tokens.
  - Created `revoked_tokens` table in PostgreSQL via new forward-only Alembic migration `004_security_and_reliability_upgrades.py`.
  - Added `POST /api/v1/auth/logout` endpoint that revokes the token's `jti`.
  - Updated `get_current_user` dependency to reject revoked tokens immediately.
- **Cryptographic Audit Log Hash Chaining**:
  - Added `prev_hash` and `entry_hash` columns to `audit_logs` table via migration.
  - Implemented `AuditService` in `backend/app/services/audit.py` that computes SHA-256 hash chains across records.
  - Added `GET /api/v1/audit/verify` endpoint verifying the tamper-evident integrity of the audit chain.
  - Instrumented audit logging for logins, logouts, user registrations, alert status updates, and investigation verdicts.
- **Strict Pydantic Validation & Ingestion Limits**:
  - Enforced `model_config = {"extra": "forbid"}` on `NormalizedEvent` schema.
  - Implemented 1MB maximum request body limit on `POST /api/v1/events/ingest`.
  - Documented `WAFMiddleware` as defense-in-depth with parameterized ORM queries as primary protection.
- **MultiFernet Key Rotation**:
  - Migrated field-level PII encryption in `backend/app/models/user.py` to `cryptography.fernet.MultiFernet`.
  - Created `docs/KEY_ROTATION.md` detailing zero-downtime key rotation procedures.
  - Created maintenance batch re-encryption script `backend/scripts/rotate_encryption_keys.py`.

### Step 3: Reliability & Observability
- **Idempotent Stream Processing**: Handled duplicate `event_id` in `backend/app/workers/event_consumer.py` gracefully via database unique index checks and `IntegrityError` rollback.
- **Worker Retries & Dead-Letter Queue (DLQ)**:
  - Added exponential backoff retry logic (up to 3 attempts) for consumer event processing.
  - Added automatic poison-pill routing to Kafka DLQ topic `vantar.events.dlq`.
- **Prometheus Observability**:
  - Added Prometheus metrics in `backend/app/metrics.py`: `vantar_events_total`, `vantar_scoring_latency_seconds`, `vantar_dlq_total`, and `vantar_alerts_total`.
  - Exposed metrics at `/api/v1/health/metrics` and root `/metrics`.
- **Structured JSON Logging**:
  - Implemented `StructuredJsonFormatter` in `backend/app/logging_config.py` including `timestamp`, `level`, `logger`, `message`, and `X-Request-ID`.
- **Readiness & Liveness Probes**:
  - Enhanced `/api/v1/health/live` and `/api/v1/health/ready` (validating live PostgreSQL connection and Kafka broker metadata).
- **Database Index Optimization**:
  - Added indexes via Alembic migration for hot queries: `alerts(status, severity, created_at, risk_score)`, `risk_scores(entity_id, calculated_at)`, and `entities(risk_score, last_seen)`.

### Step 4: Honest ML Reporting
- **Evaluation Harness**: Created `scripts/evaluate.py` executing deterministic 60/20/20 chronological train/val/test splits on synthetic data with fixed seed 42.
- **Evaluation Benchmark Documentation**: Authored `docs/EVALUATION.md` reporting:
  - PR-AUC: `0.9648`
  - ROC-AUC: `0.9991`
  - Recall @ 0.1% FPR: `84.11%`
  - Recall @ 1.0% FPR: `97.68%`
  - Operating Point at 0.30 Threshold: Precision `62.66%`, Recall `100.00%`, F1 `0.7704`, FPR `1.70%`.
- **Model Governance Cards**: Rewrote `docs/model_cards.md` covering purpose, intended use, data limitations, validation metrics, limitations, monitoring plan, and ownership.
- **Limitations Transparency**: Updated `docs/LIMITATIONS.md` with explicit known limitations regarding synthetic data, fixed weights, fixed thresholds, self-signed TLS, and simulated agents.

### Step 5: Docs Alignment
- **Positioning Alignment**: Updated `README.md` with the new positioning, "What this is NOT" section, quickstart runbook, evaluation results, and security architecture without hardcoded credentials.
- **Threat Model Update**: Updated `docs/THREAT_MODEL.md` reflecting all new controls.
- **Architecture Documentation**: Updated `docs/ARCHITECTURE.md` reflecting the live microservices topology.
