from __future__ import annotations

import jwt
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from app.config import get_settings
from app.schemas.auth import TokenPayload

settings = get_settings()

def create_access_token(user_id: int, email: str, role: str, jti: Optional[str] = None) -> str:
    """Create a new JWT access token with unique jti and shortened expiration (default 15 mins)."""
    expiry_minutes = min(settings.JWT_EXPIRATION_MINUTES, 15)
    expire = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)
    token_jti = jti or str(uuid.uuid4())
    to_encode: Dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "jti": token_jti,
        "exp": int(expire.timestamp()),
        "iat": int(datetime.now(timezone.utc).timestamp()),
    }
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[TokenPayload]:
    """Decode and validate a JWT access token."""
    try:
        decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return TokenPayload(**decoded)
    except Exception:
        return None
