# API Contract

Base URL: `/api/v1`

## Authentication
Requires a JWT Bearer token in the `Authorization` header.

## Endpoints

### Auth
- `POST /auth/login`: Authenticate and receive JWT.
- `POST /auth/register`: Register a new user.

### Alerts
- `GET /alerts`: List alerts with filtering and pagination.
- `GET /alerts/{id}`: Get alert details.
- `PATCH /alerts/{id}`: Update alert status.

### Attack Chains
- `GET /attack-chains`: List correlated attack chains.
- `GET /attack-chains/{id}`: Get chain details.
- `GET /attack-chains/{id}/timeline`: Get chronologically ordered events for a chain.

### Entities
- `GET /entities/{id}`: Get entity details.
- `GET /entities/{id}/relationships`: Get entity graph.
- `GET /entities/{id}/events`: Get events associated with an entity.

### Investigations
- `GET /investigations`: List investigations.
- `GET /investigations/{id}`: Get investigation details.
- `POST /investigations`: Start a new investigation.
- `POST /investigations/{id}/decision`: Record a decision.
- `PATCH /investigations/{id}`: Update notes/status.

### Risk
- `GET /risk/{entity_id}`: Get current risk score and SHAP explanations.
- `GET /risk/{entity_id}/history`: Get historical risk scores over time.

### Events
- `GET /events`: Search raw events.
- `GET /events/{id}`: Get event details.
- `POST /events/ingest`: Ingest a batch of external events.

### Models
- `GET /models`: List deployed ML models.
- `GET /models/{id}`: Get model details.
- `GET /models/{id}/metrics`: View performance metrics.
- `GET /models/{id}/drift`: View data drift statistics (PSI).

### System
- `GET /audit`: View audit logs for user actions.
- `GET /health`: Basic health check.
- `GET /ready`: Deep readiness check (DB, Kafka).

## Error Response Format
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": []
  }
}
```

## Pagination Format
```json
{
  "items": [],
  "total": 100,
  "page": 1,
  "size": 20,
  "pages": 5
}
```

## Rate Limiting
APIs are rate-limited per user/IP. Standard limit is 100 requests per minute.
