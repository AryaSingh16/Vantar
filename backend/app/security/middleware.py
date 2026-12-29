from __future__ import annotations

import uuid
from typing import Awaitable, Callable
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.logging_config import request_id_ctx

class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            request_id_ctx.reset(token)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

import re
import logging

waf_logger = logging.getLogger("WAF")

class WAFMiddleware(BaseHTTPMiddleware):
    """
    Lightweight regex-based Web Application Firewall (WAF) middleware.
    
    SECURITY ARCHITECTURE NOTE:
    This middleware operates strictly as DEFENSE-IN-DEPTH to detect and block noisy,
    automated vulnerability scanning. Primary application security is guaranteed by:
      1. Structural parameterized queries via SQLAlchemy ORM (guaranteeing SQLi immunity).
      2. Strict Pydantic schema validation with extra="forbid" (rejecting unexpected attributes).
      3. Content-length constraints and typed boundary parsing.
    Do not rely on this WAF as the sole barrier against sophisticated payload encoding.
    """
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        # Simple SQLi and XSS regex
        sqli_pattern = re.compile(r"(?i)(union\s+select|select\s+.*\s+from|insert\s+into\s+.*|update\s+.*\s+set|delete\s+from|drop\s+table)")
        xss_pattern = re.compile(r"(?i)(<script>|javascript:|onerror=|onload=|<img\s+src=)")
        
        # Check URL
        url_str = str(request.url)
        if sqli_pattern.search(url_str) or xss_pattern.search(url_str):
            waf_logger.warning(f"WAF BLOCKED URL: {url_str}")
            return Response(content="WAF Blocked: Malicious Payload Detected", status_code=403)
            
        # Check Body (Carefully read and replace)
        if request.method in ["POST", "PUT", "PATCH"]:
            body_bytes = await request.body()
            body_str = body_bytes.decode(errors='ignore')
            if sqli_pattern.search(body_str) or xss_pattern.search(body_str):
                waf_logger.warning(f"WAF BLOCKED BODY: {body_str[:100]}")
                return Response(content="WAF Blocked: Malicious Payload Detected", status_code=403)
                
            # Reconstruct the request so downstream can read the body
            async def receive():
                return {"type": "http.request", "body": body_bytes}
            request._receive = receive
            
        return await call_next(request)

def add_cors_middleware(app: FastAPI, origins: str) -> None:
    """Configure CORS for the application."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in origins.split(",")],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
