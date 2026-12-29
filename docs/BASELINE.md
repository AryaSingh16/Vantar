# Vantar Baseline Audit & System Health Report

**Audit Date**: 2026-11-03  
**Auditor**: Senior Fraud/AML Platform & Security Systems Engineer  
**System**: Vantar (FastAPI + Kafka KRaft + PostgreSQL + LightGBM/SHAP + React + Traefik)

---

## 1. System Positioning & Architectural Mandate

> **Core Positioning**:  
> "Vantar is an open prototype for stopping victim-authorized UPI scam payments before they complete, and for tracing and freezing the money as it moves through mule accounts if they don't get stopped."  
> *Vantar is NOT a replacement for bank core fraud engines, NPCI/RBI central switches, or enterprise SIEM platforms.* Baseline typologies preserved: structuring, layering, mule rings, synthetic identity, and ATO-to-cashout.

---

## 2. Baseline Status Matrix

| Component | Status | Verification Method | Notes |
| :--- | :--- | :--- | :--- |
| **FastAPI Backend (`fb-api`)** | ✅ WORKING | `curl.exe -k https://localhost/api/v1/health` | Returns 200 OK with DB connectivity and status report. |
| **PostgreSQL 15 (`fb-postgres`)** | ✅ WORKING | Direct SQL query via `psql` | Migrations applied, tables populated, relational constraints active. |
| **Kafka 3.7 KRaft (`fb-kafka`)** | ✅ WORKING | Consumer/Producer logs | Single-node KRaft broker handles event streaming reliably. |
| **Worker Engine (`fb-worker`)** | ✅ WORKING | `docker logs fb-worker` | Consumes from Kafka, updates entity graph, generates alerts and risk scores. |
| **Event Generator (`fb-event-generator`)**| ✅ WORKING | `docker logs fb-event-generator` | Replays synthetic scam/fraud stream into API ingestion endpoint. |
| **Traefik Reverse Proxy (`fb-traefik`)** | ✅ WORKING | HTTPS port 443 proxy inspection | Routes `/api/*` to FastAPI, `/` to React frontend with TLS termination. |
| **React Frontend (`fb-frontend`)** | ✅ WORKING | HTTP 200 via Traefik | Vite + React frontend builds and serves SOC dashboard. |
| **Pytest Suite (`backend/tests`)** | ✅ 17/17 PASS | `pytest backend/tests` | All unit, feature, auth, and pipeline tests passing. |
| **Demo Seeding (`seed_demo.py`)** | ✅ IDEMPOTENT | `docker compose exec api python -m scripts.seed_demo` | Safely skips on existing data via marker check. |

---

## 3. Broken Components & Minimal Fixes Applied

### A. Attack Chain Summary NoneType Failure
- **File**: `backend/app/services/attack_chain.py`
- **Symptom**: `AttributeError: 'NoneType' object has no attribute 'get'` during `pytest backend/tests/test_attack_chain.py`.
- **Root Cause**: `Event.details` can be `None` when events are constructed in tests or from network payloads lacking details. In addition, the generated string diverged from the test contract.
- **Fix**: Guarded `e.details` with `if e.details:` before calling `.get('amount')` and aligned summary string formatting with test expectations while retaining entity detail annotations.

### B. Missing `JWT_SECRET_KEY` in Test Harness
- **File**: `backend/tests/conftest.py`
- **Symptom**: `pydantic_core.ValidationError: 1 validation error for Settings: JWT_SECRET_KEY Field required` when running `pytest` in an environment without a loaded `.env`.
- **Root Cause**: `Settings` declared `JWT_SECRET_KEY: str` without a test harness default.
- **Fix**: Injected `os.environ.setdefault("JWT_SECRET_KEY", ...)` inside `backend/tests/conftest.py`.

### C. Deprecated `datetime.utcnow()`
- **File**: `backend/app/api/health.py`
- **Symptom**: Python 3.12+ `DeprecationWarning: datetime.datetime.utcnow() is deprecated`.
- **Fix**: Replaced with `datetime.now(timezone.utc)`.

### D. Docker Compose Exec Target in Makefile
- **File**: `Makefile`
- **Symptom**: `make demo` failed with `service "fb-api" is not running`.
- **Root Cause**: `docker compose exec` requires the service name defined in `docker-compose.yml` (`api`), not the container name (`fb-api`).
- **Fix**: Updated `Makefile` to target `docker compose exec api ...`.

---

## 4. Flaky Areas & Technical Debt Identified

1. **Docker Build Context Overhead**:
   - `docker compose build` previously transferred `frontend/node_modules` (over 190MB) into the Docker daemon context on every build.
   - **Resolution**: Created root `.dockerignore` and `frontend/.dockerignore` to exclude `node_modules`, `dist`, `.git`, `.pytest_cache`, and temporary files.

2. **Secrets & Credential Hygiene**:
   - Hardcoded admin credentials (`VantarAdmin2026!`) existed in `frontend/src/pages/Login.tsx` default input state and `seed_users.py`.
   - Committed TLS certificate private key in `docker/traefik/certs/vantar.key`.
   - `.env.example` and documentation referenced explicit default credentials.

3. **Legacy File Duplicates & Inconsistent Naming**:
   - `scripts/seed.py` was an orphaned stub that did not connect to the database. Marked as deprecated with clear redirection to `seed_demo.py` and `seed_users.py`.
   - Multiple references to "Fusion Bridge" in API titles, log messages, and documentation replaced with "Vantar".

---

## 5. Baseline Verification Log

```bash
# Pytest
pytest backend/tests
======================== 17 passed, 0 warnings in 4.60s ========================

# Service Health
curl.exe -k https://localhost/api/v1/health
{"status":"healthy","service":"vantar-api","ml_model_loaded":false,"database":"connected","timestamp":"2026-11-03T06:05:28.600737+00:00"}

# Demo Seed
docker compose exec api python -m scripts.seed_demo
Demo data already present. Skipping (re-run is idempotent).
```
