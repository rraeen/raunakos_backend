"""Create recommended MongoDB indexes (also run automatically on app startup)."""

import asyncio

from app.db.client import close_db, connect_db
from app.db.indexes import ensure_indexes


async def main() -> None:
    await connect_db()
    await ensure_indexes()
    await close_db()
    print("Indexes ensured.")


if __name__ == "__main__":
    asyncio.run(main())
