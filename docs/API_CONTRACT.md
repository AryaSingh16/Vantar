# API Contract

Base URL: `/api/v1`

## Authentication
Protected endpoints require a JWT Bearer token in the `Authorization` header.

## Endpoints

### Auth (`/auth`)
- `POST /auth/token`: OAuth2 password form login; returns a JWT access token.
- `POST /auth/login`: JSON login (`LoginRequest`); returns a JWT access token and user metadata (`LoginResponse`).
- `POST /auth/register`: Register a new user (`201 Created`, `UserResponse`).
- `POST /auth/logout`: Revoke the caller's current JWT `jti` via the `revoked_tokens` table.

### Alerts (`/alerts`)
- `GET /alerts/`: List alerts.
- `GET /alerts/{alert_id}`: Get alert details.
- `PATCH /alerts/{alert_id}/status`: Update alert status.

### Attack Chains (`/attack-chains`)
- `GET /attack-chains/`: List correlated attack chains.
- `GET /attack-chains/{chain_id_or_pk}`: Get attack chain details and associated events.

### Entities (`/entities`)
- `GET /entities/`: List resolved entities.
- `GET /entities/mule-networks`: List detected mule account clusters.
- `GET /entities/{entity_id}/graph`: Get entity relationship graph.

### Investigations (`/investigations`)
- `GET /investigations/`: List investigations.
- `GET /investigations/{investigation_id}`: Get investigation details, context, and explainability payload.
- `POST /investigations/`: Create a new investigation.
- `POST /investigations/{investigation_id}/decisions`: Record an analyst verdict.

### Risk (`/risk`)
- `GET /risk/scores`: List computed entity risk scores.

### Events & Streaming (`/events`, `/stream`)
- `POST /events/ingest`: Ingest a normalized event (`202 Accepted`, 1 MB body limit, strict `extra="forbid"` schema).
- `GET /events/stats`: Return aggregate event statistics.
- `GET /stream/`: Server-Sent Events (SSE) live signal stream.

### Machine Learning (`/ml`)
- `POST /ml/train`: Trigger background training on events in the database (admin only).

### Audit & Observability (`/audit`, `/health`, root `/metrics`)
- `GET /audit/logs`: Retrieve hash-chained audit logs.
- `GET /audit/verify`: Verify SHA-256 hash-chain integrity across audit logs.
- `GET /health`: Basic health check (DB connectivity & status).
- `GET /health/live`: Liveness probe.
- `GET /health/ready`: Readiness probe (PostgreSQL and Kafka metadata).
- `GET /health/metrics` and `GET /metrics`: Prometheus exposition metrics.

## Error Response Format
Standard FastAPI JSON errors:
```json
{
  "detail": "Human readable error message"
}
```

## Rate Limiting
API routes are rate-limited per client IP via SlowAPI (default `200/minute`), with login lockout protection (`LoginLockoutManager`: 5 failed attempts within 5 minutes locks the user/IP for 15 minutes).
