# Vantar Architecture & Technical Specification

> **Positioning**: Vantar is an open prototype for stopping victim-authorized UPI scam payments before they complete, and for tracing and freezing the money as it moves through mule accounts if they don't get stopped.

---

## 1. System Architecture Overview

Vantar is built on a decoupled, asynchronous microservices architecture containerized via Docker Compose. It combines real-time streaming (Apache Kafka KRaft), relational ACID persistence (PostgreSQL 15), gradient-boosted ML inference (LightGBM + TreeSHAP), and an edge reverse proxy (Traefik v2).

```mermaid
flowchart TD
    subgraph Edge Layer
        User[Browser Client]
        Traefik[Traefik v2 Reverse Proxy / TLS]
    end

    subgraph Application Layer
        API[FastAPI Backend - Port 8000]
        Frontend[React Vite SPA - Port 3000]
    end

    subgraph Messaging & Processing Layer
        Kafka[Apache Kafka 3.7 KRaft]
        Worker[Python Stream Worker]
        DLQ[Topic: vantar.events.dlq]
    end

    subgraph Data & Storage Layer
        Postgres[(PostgreSQL 15)]
    end

    User -->|HTTPS 443| Traefik
    Traefik -->|/| Frontend
    Traefik -->|/api/*| API

    API -->|Produce Events| Kafka
    Kafka -->|fb.events.normalized| Worker
    Worker -->|Failed > 3 attempts| DLQ
    Worker -->|Entity Resolution & Risk Scoring| Postgres
    API -->|Read & Write| Postgres
```

---

## 2. Component Specifications

### A. Traefik Reverse Proxy (`fb-traefik`)
- Listens on `80` (HTTP), `443` (HTTPS), and `8081` (Dashboard).
- Terminates TLS using certificates generated via `scripts/gen_dev_certs.sh`.
- Routes `/api/*` to the FastAPI backend and `/` to the React frontend.

### B. FastAPI Backend (`fb-api`)
- Async REST API exposing health, metrics, event ingestion, authentication, alerts, investigations, and audit verification.
- **Security Middleware**: `SecurityHeadersMiddleware`, `WAFMiddleware` (defense-in-depth), and `RequestIdMiddleware` (propagating `X-Request-ID` across structured JSON logs).
- **Rate Limiting & Lockout**: In-process `LoginLockoutManager` enforcing sliding window lockout on `/login` and `/token`.
- **JWT Management**: Signs tokens using HS256 with 15-minute expiration and unique `jti`. Validates against `revoked_tokens` table on every authenticated request.
- **Prometheus Metrics**: Exposes `/metrics` with `vantar_events_total`, `vantar_scoring_latency_seconds`, `vantar_dlq_total`, and `vantar_alerts_total`.

### C. Streaming & Message Broker (`fb-kafka`)
- Apache Kafka 3.7.0 running in KRaft mode (no Zookeeper).
- Primary topic: `fb.events.normalized`.
- Dead-Letter Queue topic: `vantar.events.dlq`.

### D. Event Processing Worker (`fb-worker`)
- Consumes from `fb.events.normalized`.
- **Idempotency**: Detects duplicate `event_id` and gracefully rolls back on unique constraint conflicts.
- **Resilience**: Up to 3 retries with exponential backoff before routing poison-pill events to `vantar.events.dlq`.
- **Pipeline Stages**:
  1. Ingestion & Validation.
  2. Entity Resolution & Graph Upsert.
  3. Temporal Correlation (rolling 50-event history).
  4. ML & Heuristic Scoring (LightGBM `fusion_v1`).
  5. Attack Chain Correlation & Dynamic Alert Dispatch.

### E. PostgreSQL 15 Database (`fb-postgres`)
- Relational schema managed via forward-only Alembic migrations.
- Stores `events`, `entities`, `entity_relationships`, `alerts`, `attack_chains`, `investigations`, `analyst_decisions`, `users`, `revoked_tokens`, and `audit_logs`.
- Indexes optimized for high-volume operational queries (`alerts(status, severity, created_at, risk_score)`, `risk_scores(entity_id, calculated_at)`, `entities(risk_score, last_seen)`).

### F. React Frontend (`fb-frontend`)
- High-density analyst workbench built with React, Vite, TypeScript, Tailwind CSS, and Recharts.
- Real-time event streaming via Server-Sent Events (`/api/v1/stream`).
- Provides 4-quadrant investigation console: attack timeline, SHAP explainability bar chart, entity graph view, and analyst verdict submission.
