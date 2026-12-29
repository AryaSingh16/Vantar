import asyncio
import os
import secrets
import sys

# Add the backend directory to sys.path to allow imports when running as a script
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import async_session_maker
from app.models.user import User
from app.security.auth import hash_password

async def seed_users():
    async with async_session_maker() as session:
        # Passwords sourced securely from environment or cryptographically generated
        admin_pass = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(16)
        analyst_pass = os.environ.get("ANALYST_PASSWORD") or secrets.token_urlsafe(16)
        
        # Check and create admin
        admin = await session.execute(select(User).where(User.username == "admin"))
        if not admin.scalars().first():
            new_admin = User(
                username="admin",
                email="admin@vantar.io",
                hashed_password=hash_password(admin_pass),
                role="ADMIN"
            )
            session.add(new_admin)
            print(f"[SECURITY NOTE] Initial admin credentials generated - Username: admin, Password: {admin_pass}")
        else:
            print("User 'admin' already exists. Skipping creation.")
            
        # Check and create analyst
        analyst = await session.execute(select(User).where(User.username == "analyst"))
        if not analyst.scalars().first():
            new_analyst = User(
                username="analyst",
                email="analyst@vantar.io",
                hashed_password=hash_password(analyst_pass),
                role="ANALYST"
            )
            session.add(new_analyst)
            print(f"[SECURITY NOTE] Initial analyst credentials generated - Username: analyst, Password: {analyst_pass}")
        else:
            print("User 'analyst' already exists. Skipping creation.")
            
        await session.commit()
        print("Users seed check complete.")

if __name__ == "__main__":
    asyncio.run(seed_users())
