from __future__ import annotations

from typing import Optional
from datetime import datetime
from pydantic import EmailStr, Field

from app.schemas.common import FusionBaseModel, UserRole

class LoginRequest(FusionBaseModel):
    username: str
    password: str

class RegisterRequest(FusionBaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.ANALYST

class UserResponse(FusionBaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None

class LoginResponse(FusionBaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[UserResponse] = None

class TokenPayload(FusionBaseModel):
    sub: str
    email: str
    role: UserRole
    jti: Optional[str] = None
    exp: int
    iat: int
