import asyncio
import os
import secrets
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import async_session_maker
from app.models.user import User
from app.security.auth import hash_password

async def reset_admin():
    async with async_session_maker() as session:
        admin = await session.execute(select(User).where(User.username == "admin"))
        user = admin.scalars().first()
        if user:
            new_password = os.environ.get("NEW_ADMIN_PASSWORD") or secrets.token_urlsafe(16)
            user.hashed_password = hash_password(new_password)
            await session.commit()
            print(f"[SECURITY NOTE] Admin password successfully reset - Password: {new_password}")
        else:
            print("Admin user not found. Please run seed_users.py first.")

if __name__ == "__main__":
    asyncio.run(reset_admin())
