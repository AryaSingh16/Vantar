# Operations Runbook

## Prerequisites
- Docker Engine 24+
- Docker Compose v2
- Node.js 20+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

## Startup Procedure
1. Verify `.env` is populated correctly.
2. Run `docker compose up -d postgres kafka`
3. Wait 15 seconds for services to initialize.
4. Run migrations: `make migrate`
5. Start remaining services: `docker compose up -d`

## Shutdown Procedure
Use `docker compose down` for a graceful shutdown. 
To completely wipe data, use `docker compose down -v` (this destroys the database volume).

## Database Migrations
We use Alembic for schema migrations.
- Create a migration: `make migrate-create MSG="add new table"`
- Apply migrations: `make migrate`
- Rollback: `make migrate-rollback`

## Logs
- Tail all logs: `docker compose logs -f`
- Tail specific service: `docker compose logs -f api` or `docker compose logs -f worker`
Logs are output in JSON format when `APP_ENV=production`.

## Health Checks
All services define Docker healthchecks.
You can manually verify the API via `curl -k https://localhost/api/v1/health` (and readiness via `curl -k https://localhost/api/v1/health/ready`).

## Common Troubleshooting
- **Kafka connection errors**: Ensure KRaft mode initialized correctly. Restart the kafka container and check logs for `CLUSTER_ID` mismatches.
- **Database authentication failures**: Ensure `DATABASE_URL` matches the credentials in the `postgres` block of `docker-compose.yml`.
- **Frontend can't reach API**: Check `VITE_API_URL` in frontend environment configuration and ensure CORS origins are set correctly on the backend.

## Backup and Restore
Use standard `pg_dump` and `pg_restore` against the `vantar-postgres` container.

## Scaling Considerations
- The API is stateless and can scale horizontally.
- Workers can scale out to match Kafka partition counts.
- Kafka and PostgreSQL require dedicated storage and memory tuning for production workloads.
