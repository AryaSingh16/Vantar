.PHONY: help install dev test lint format migrate demo clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Development
install: ## Install all dependencies
	cd backend && pip install -e ".[dev]"
	cd frontend && npm install

dev: ## Start development environment (Docker)
	docker compose up -d
	@echo "Waiting for services to be healthy..."
	@sleep 10
	@echo "Running migrations..."
	cd backend && alembic upgrade head
	@echo "Vantar is running!"
	@echo "  API: https://localhost/api/v1/health (direct: http://localhost:8000)"
	@echo "  API Docs: https://localhost/docs"
	@echo "  Frontend: https://localhost (direct: http://localhost:3000)"

dev-down: ## Stop development environment
	docker compose down

# Database
migrate: ## Run database migrations
	cd backend && alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MSG="description")
	cd backend && alembic revision --autogenerate -m "$(MSG)"

migrate-rollback: ## Rollback last migration
	cd backend && alembic downgrade -1

# Testing
test: ## Run all tests
	cd backend && python -m pytest tests/ -v --tb=short

test-unit: ## Run unit tests only
	cd backend && python -m pytest tests/unit/ -v

test-integration: ## Run integration tests
	cd backend && python -m pytest tests/integration/ -v

test-security: ## Run security tests
	cd backend && python -m pytest tests/security/ -v

test-e2e: ## Run end-to-end tests
	cd backend && python -m pytest tests/e2e/ -v

test-cov: ## Run tests with coverage
	cd backend && python -m pytest tests/ -v --cov=app --cov-report=html

security-scan: ## Run SAST, dependency, and container vulnerability scans
	bash scripts/security-scan.sh

# Code Quality
lint: ## Run linter
	cd backend && ruff check .

format: ## Format code
	cd backend && ruff format .

lint-fix: ## Fix linting issues
	cd backend && ruff check --fix .

# Data Generation
generate: ## Generate synthetic events (usage: make generate EVENTS=50000 SEED=42)
	cd backend && python -m generators --events $(or $(EVENTS),50000) --seed $(or $(SEED),42) --output data/events.jsonl

# Demo
demo: ## Run full demo scenario
	@echo "=== Vantar Demo ==="
	@echo "Step 1: Starting infrastructure..."
	docker compose up -d postgres kafka
	@sleep 5
	@echo "Step 2: Starting application..."
	docker compose up -d
	@echo "Step 3: Seeding demo data..."
	docker compose exec api python -m scripts.seed_demo
	@echo ""
	@echo "=== Demo Ready ==="
	@echo "  API:      https://localhost/api/v1/health"
	@echo "  API Docs: https://localhost/docs"
	@echo "  Frontend: https://localhost"
	@echo ""

demo-reset: ## Clear app data and run deterministic cross-domain scenario
	docker compose exec api python -m scripts.demo_reset

replay: ## Stream real dataset events into live pipeline (usage: make replay SPEED=5)
	docker compose exec api python -m scripts.replay --speed $(or $(SPEED),5)

# Docker
build: ## Build all Docker images
	docker compose build

clean: ## Clean up generated files and Docker volumes
	docker compose down -v
	rm -rf backend/__pycache__ backend/.pytest_cache backend/.ruff_cache
	rm -rf frontend/node_modules frontend/dist
	rm -rf backend/data/*.jsonl backend/data/*.json
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@echo "Cleaned up."

# Logs
logs: ## Show all service logs
	docker compose logs -f

logs-api: ## Show API logs
	docker compose logs -f api

logs-worker: ## Show worker logs
	docker compose logs -f worker
