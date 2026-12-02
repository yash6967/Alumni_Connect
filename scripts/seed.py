"""Create fictional local development seed data.

Run with: python scripts/seed.py
"""

import asyncio
from uuid import uuid4

from sqlalchemy import text

from app.db.session import SessionLocal


async def seed() -> None:
    async with SessionLocal() as db:
        await db.execute(
            text(
                """
                INSERT INTO institutes (id, name, timezone)
                VALUES (:id, 'Alumni Institute', 'Asia/Kolkata')
                ON CONFLICT DO NOTHING
                """
            ),
            {"id": uuid4()},
        )
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())
