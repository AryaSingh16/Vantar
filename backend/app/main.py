from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.security.middleware import RequestIdMiddleware, SecurityHeadersMiddleware, WAFMiddleware, add_cors_middleware
from app.api.health import router as health_router
from app.api.events import router as events_router
from app.services.kafka_producer import producer_service
from app.api.auth import router as auth_router
from app.api.alerts import router as alerts_router
from app.api.attack_chains import router as attack_chains_router
from app.api.investigations import router as investigations_router
from app.api.stream import router as stream_router
from app.api.entities import router as entities_router
from app.api.risk import router as risk_router
from app.api.ml import router as ml_router
from app.api.audit import router as audit_router
from app.metrics import get_metrics_output

logger = logging.getLogger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Vantar API...")
    await producer_service.start()
    yield
    # Shutdown
    logger.info("Stopping Vantar API...")
    await producer_service.stop()

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# WAF & DDoS Simulation via Rate Limiting
# Note: In production, TLS termination, WAF, and global rate limiting 
# would be handled at the edge by Traefik/Nginx or an API Gateway like Kong.
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

app = FastAPI(
    title="Vantar API",
    description="Vantar Prototype for Stopping Victim-Authorized UPI Scam Payments and Mule Account Tracing",
    version="0.1.0",
    lifespan=lifespan,
)

# Register rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware
add_cors_middleware(app, settings.CORS_ORIGINS)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(WAFMiddleware)
app.add_middleware(RequestIdMiddleware)

# Routers
app.include_router(health_router, prefix="/api/v1/health", tags=["Health"])
app.include_router(events_router, prefix="/api/v1/events", tags=["Events"])
app.include_router(ml_router, prefix="/api/v1/ml", tags=["Machine Learning"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(alerts_router, prefix="/api/v1/alerts", tags=["Alerts"])
app.include_router(attack_chains_router, prefix="/api/v1/attack-chains", tags=["Attack Chains"])
app.include_router(investigations_router, prefix="/api/v1/investigations", tags=["Investigations"])
app.include_router(stream_router, prefix="/api/v1/stream", tags=["Streaming"])
app.include_router(entities_router, prefix="/api/v1/entities", tags=["Entities"])
app.include_router(risk_router, prefix="/api/v1/risk", tags=["Risk"])
app.include_router(audit_router, prefix="/api/v1/audit", tags=["Audit"])

@app.get("/metrics", tags=["Observability"])
async def root_metrics():
    """Prometheus exposition metrics endpoint for scraper agents."""
    content, content_type = get_metrics_output()
    return Response(content=content, media_type=content_type)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
