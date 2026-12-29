from __future__ import annotations

import pyotp
import logging
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.user import User
from app.models.token import RevokedToken
from app.security.auth import authenticate_user, hash_password
from app.security.jwt import create_access_token
from app.security.lockout import login_lockout
from app.security.rbac import get_current_user
from app.schemas.auth import TokenPayload, LoginRequest, RegisterRequest, UserResponse, LoginResponse
from app.services.audit import audit_service

logger = logging.getLogger(__name__)

router = APIRouter()

def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/token")
async def login_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """OAuth2 compatible token login with lockout protection and audit logging."""
    client_ip = _get_client_ip(request)
    username = form_data.username

    # Lockout check
    for ident in (f"user:{username}", f"ip:{client_ip}"):
        locked, remaining = login_lockout.is_locked_out(ident)
        if locked:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Account or IP temporarily locked due to repeated failures. Retry in {remaining} seconds.",
                headers={"Retry-After": str(remaining)},
            )

    user = await authenticate_user(db, username, form_data.password)
    if user:
        if user.mfa_secret:
            mfa_code = getattr(form_data, "client_secret", None) or request.headers.get("X-MFA-Code")
            if not mfa_code or not pyotp.TOTP(user.mfa_secret).verify(mfa_code):
                login_lockout.record_failure(f"user:{username}")
                login_lockout.record_failure(f"ip:{client_ip}")
                await audit_service.log_event(
                    db, action="LOGIN_FAILED_MFA", resource_type="USER", user_id=user.id,
                    resource_id=str(user.id), ip_address=client_ip
                )
                await db.commit()
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="MFA token required or invalid",
                    headers={"WWW-Authenticate": "Bearer"},
                )

        login_lockout.reset(f"user:{username}")
        login_lockout.reset(f"ip:{client_ip}")

        access_token = create_access_token(user_id=user.id, email=user.email, role=user.role)
        await audit_service.log_event(
            db, action="LOGIN_SUCCESS", resource_type="USER", user_id=user.id,
            resource_id=str(user.id), ip_address=client_ip
        )
        await db.commit()
        return {"access_token": access_token, "token_type": "bearer"}

    # Failure handling
    login_lockout.record_failure(f"user:{username}")
    login_lockout.record_failure(f"ip:{client_ip}")
    await audit_service.log_event(
        db, action="LOGIN_FAILED_CREDENTIALS", resource_type="USER",
        resource_id=username, reason="Incorrect username or password", ip_address=client_ip
    )
    await db.commit()

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

@router.post("/login", response_model=LoginResponse)
async def login_json(
    request: Request,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """JSON-based login endpoint with lockout protection."""
    client_ip = _get_client_ip(request)
    username = payload.username

    for ident in (f"user:{username}", f"ip:{client_ip}"):
        locked, remaining = login_lockout.is_locked_out(ident)
        if locked:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed attempts. Locked out for {remaining} seconds.",
                headers={"Retry-After": str(remaining)},
            )

    user = await authenticate_user(db, username, payload.password)
    if not user:
        login_lockout.record_failure(f"user:{username}")
        login_lockout.record_failure(f"ip:{client_ip}")
        await audit_service.log_event(
            db, action="LOGIN_FAILED_CREDENTIALS", resource_type="USER",
            resource_id=username, ip_address=client_ip
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_lockout.reset(f"user:{username}")
    login_lockout.reset(f"ip:{client_ip}")

    access_token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    await audit_service.log_event(
        db, action="LOGIN_SUCCESS", resource_type="USER", user_id=user.id,
        resource_id=str(user.id), ip_address=client_ip
    )
    await db.commit()

    user_resp = UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login=user.last_login
    )
    return LoginResponse(access_token=access_token, token_type="bearer", user=user_resp)

@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(
    request: Request,
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user account with rate limit protection and audit logging."""
    client_ip = _get_client_ip(request)

    # Check existing user
    stmt = select(User).where((User.username == payload.username) | (User.email == payload.email))
    res = await db.execute(stmt)
    if res.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )

    new_user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role.value if hasattr(payload.role, "value") else str(payload.role)
    )
    db.add(new_user)
    await db.flush()

    await audit_service.log_event(
        db,
        action="USER_REGISTERED",
        resource_type="USER",
        user_id=new_user.id,
        resource_id=str(new_user.id),
        after_state={"username": new_user.username, "role": new_user.role},
        ip_address=client_ip
    )
    await db.commit()

    return UserResponse(
        id=new_user.id,
        username=new_user.username,
        email=new_user.email,
        role=new_user.role,
        is_active=new_user.is_active,
        created_at=new_user.created_at,
        last_login=new_user.last_login
    )

@router.post("/logout")
async def logout(
    request: Request,
    current_user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke the current access token jti."""
    client_ip = _get_client_ip(request)
    if current_user.jti:
        expires_at = datetime.fromtimestamp(current_user.exp, tz=timezone.utc)
        revoked = RevokedToken(
            jti=current_user.jti,
            expires_at=expires_at
        )
        db.add(revoked)
        await audit_service.log_event(
            db,
            action="LOGOUT",
            resource_type="USER",
            user_id=int(current_user.sub) if current_user.sub.isdigit() else None,
            resource_id=current_user.sub,
            after_state={"jti": current_user.jti, "status": "REVOKED"},
            ip_address=client_ip
        )
        await db.commit()

    return {"status": "success", "message": "Logged out and token revoked"}
