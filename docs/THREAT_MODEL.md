# Vantar Threat Model & Security Controls

This document details the threat landscape, asset valuation, and defensive controls implemented within the Vantar prototype.

---

## 1. Protected Assets & Critical Boundaries

| Asset | Sensitivity | Primary Threat Vector | Storage & Transit Protection |
| :--- | :--- | :--- | :--- |
| **User & Analyst Credentials** | Critical | Credential stuffing, brute-force | Argon2id password hashing; in-process lockout tracking. |
| **PII (Analyst & User Emails)** | High | Database dump exfiltration | MultiFernet field-level encryption at rest; key rotation runbook. |
| **Session & Auth Tokens** | Critical | Replay attacks, token theft | 15-minute access token lifespan; `jti` tracking; PostgreSQL revocation table. |
| **Audit Logs & Case Verdicts** | High | Insider tampering, log deletion | Cryptographic SHA-256 hash chaining (`prev_hash` + row hash); `GET /audit/verify`. |
| **Raw Event Pipeline** | Medium | Poison pill payloads, buffer bloat | 1MB max body check; Pydantic `extra="forbid"`; DLQ on failure. |
| **ML Model Artifacts** | Medium | Model inversion, unauthorized swap | Role-based model registry access; checksum validation on startup. |

---

## 2. Threat Actors & Attack Scenarios

1. **External Cybercriminal**: Attempts brute-force against analyst login or sends malformed payloads to crash the ingestion pipeline.
2. **Scam Mule Operator / Adversary**: Attempts rapid funds structuring or token replay to bypass transaction velocity heuristics.
3. **Malicious Insider / Rogue Analyst**: Attempts to covertly alter alert statuses or modify investigation verdicts without leaving a trace.
4. **Unauthorized Network Sniffer**: Attempts to inspect API traffic or retrieve unencrypted session tokens in transit.

---

## 3. Threat Mitigation Matrix

| Threat | Description | Implemented Mitigation | Verification Check |
| :--- | :--- | :--- | :--- |
| **Brute-Force & Credential Stuffing** | Automated password guessing on `/login` or `/token`. | `LoginLockoutManager`: 5 failures within 5 minutes triggers a 15-minute lockout on user and client IP. | `pytest backend/tests/test_security_upgrades.py` |
| **Stolen Token Replay** | Attacker intercepts a valid JWT and attempts prolonged API access. | Access token lifespan shortened to 15 minutes; `jti` validated on every request against `revoked_tokens` table. | `POST /api/v1/auth/logout` |
| **Audit Log Tampering** | Rogue user alters database records to hide fraud approvals. | Cryptographic SHA-256 hash chaining across all audit records; verification via `GET /api/v1/audit/verify`. | `GET /api/v1/audit/verify` returns 400/error if chain is broken. |
| **PII Data Exposure at Rest** | Plaintext user/analyst emails exposed via SQL dumps. | `MultiFernet` AES-CBC encryption at rest; supports non-breaking multi-key rotation. | `docs/KEY_ROTATION.md` |
| **Poison Pill Ingestion Crash** | Malformed event crash-loops Kafka consumers. | Worker retries with exponential backoff (3 attempts), then routes failed payloads to Dead Letter Queue (`vantar.events.dlq`). | `docker logs vantar-worker` |
| **SQL Injection (SQLi)** | Arbitrary SQL commands injected into API routes. | Structural parameterized queries via SQLAlchemy ORM; secondary regex WAF middleware defense-in-depth. | Security scan via Bandit (`bandit -r backend/app`). |
| **Arbitrary Payload Injection** | Extra unexpected JSON fields sent to bypass schema. | Strict Pydantic models with `model_config = {"extra": "forbid"}` and 1MB body limit. | HTTP 422 Unprocessable Entity / 413 Payload Too Large. |
| **Cleartext Wire Sniffing** | Unencrypted HTTP traffic on local or network interface. | Traefik TLS termination on port 443; dev cert script (`scripts/gen_dev_certs.sh`). | Automated HTTPS routing. |

---

## 4. Residual Risks & Future Production Hardening

1. **Distributed Lockout Coordination**: In-process lockout tracking operates per API instance; a multi-instance production cluster requires Redis-backed shared sliding windows.
2. **Mutual TLS (mTLS)**: Kafka cluster communication currently operates within the Docker private bridge network without mutual TLS client authentication between internal workers.
3. **Hardware Token MFA**: TOTP MFA is supported; future production releases should require FIDO2/WebAuthn hardware security keys for tier-1 fraud analysts.
