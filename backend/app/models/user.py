from __future__ import annotations

import os
from typing import Optional
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from cryptography.fernet import Fernet, MultiFernet

from app.database import Base

def _get_multi_fernet() -> MultiFernet:
    keys_str = os.environ.get("FIELD_ENCRYPTION_KEYS") or os.environ.get("FIELD_ENCRYPTION_KEY")
    if keys_str:
        raw_keys = [k.strip() for k in keys_str.split(",") if k.strip()]
        fernets = [Fernet(k.encode() if isinstance(k, str) else k) for k in raw_keys]
    else:
        # Default key for development & offline testing
        default_key = b"2b_b-wLqN_rD5aKqR4N9K1yXQ6jS9tM0wB2xL8pZ7yA="
        fernets = [Fernet(default_key)]
    return MultiFernet(fernets)

multi_fernet = _get_multi_fernet()

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    
    # Data Security: Encrypted at rest via MultiFernet
    _encrypted_email: Mapped[str] = mapped_column("email", String(255), unique=True, nullable=False)
    
    @property
    def email(self) -> str:
        try:
            return multi_fernet.decrypt(self._encrypted_email.encode()).decode()
        except Exception:
            return self._encrypted_email # fallback for pre-existing unencrypted rows
            
    @email.setter
    def email(self, value: str):
        self._encrypted_email = multi_fernet.encrypt(value.encode()).decode()
        
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="ANALYST")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # IAM: Support for PyOTP TOTP MFA
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
