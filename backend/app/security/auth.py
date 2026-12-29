from __future__ import annotations

from typing import Optional
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User

password_hash = PasswordHash((Argon2Hasher(),))

def hash_password(password: str) -> str:
    """Hash a password using Argon2."""
    return password_hash.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain password against a hash."""
    return password_hash.verify(plain, hashed)

async def authenticate_user(db_session: AsyncSession, username: str, password: str) -> Optional[User]:
    """Authenticate a user and return the User object if successful."""
    result = await db_session.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    
    if not user:
        return None
        
    if not verify_password(password, user.hashed_password):
        return None
        
    return user
