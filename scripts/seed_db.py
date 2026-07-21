"""Optional seed script for local development."""

import asyncio

from app.auth.jwt import hash_password
from app.db.client import close_db, connect_db
from app.db.indexes import ensure_indexes
from app.db.repositories.users import users_repo


async def main() -> None:
    await connect_db()
    await ensure_indexes()

    email = "demo@agentruntime.local"
    existing = await users_repo.get_by_email(email)
    if existing:
        print(f"User already exists: {email}")
    else:
        user = await users_repo.create_user(
            email=email,
            name="Demo User",
            password_hash=hash_password("demo1234"),
        )
        print(f"Created demo user: {email} / demo1234 id={user['_id']}")

    await close_db()


if __name__ == "__main__":
    asyncio.run(main())
