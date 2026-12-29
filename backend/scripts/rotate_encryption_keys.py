"""Batch re-encryption script for rotating field-level PII encryption keys."""
import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.database import async_session_maker
from app.models.user import User

async def rotate_keys():
    print("Starting field-level PII key rotation...")
    async with async_session_maker() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        rotated_count = 0
        for user in users:
            # Re-assigning email decrypts with whatever key works and re-encrypts with primary key
            plain = user.email
            user.email = plain
            rotated_count += 1
        await session.commit()
        print(f"Key rotation complete. Re-encrypted {rotated_count} user records with primary key.")

if __name__ == "__main__":
    asyncio.run(rotate_keys())
