from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config.settings import settings
from app.utils.exceptions import AppError
from app.utils.logging import get_logger

logger = get_logger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> AsyncIOMotorDatabase:
    global _client, _db

    if not settings.mongodb_uri:
        raise AppError(
            "MONGODB_URI is not configured",
            code="DB_CONFIG_ERROR",
            status_code=500,
        )

    _client = AsyncIOMotorClient(settings.mongodb_uri)
    _db = _client[settings.database_name]
    await _client.admin.command("ping")
    logger.info("mongodb_connected", database=settings.database_name)
    return _db


async def close_db() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
        logger.info("mongodb_disconnected")
    _client = None
    _db = None


def get_database() -> AsyncIOMotorDatabase:
    if _db is None:
        raise AppError(
            "Database is not connected",
            code="DB_NOT_CONNECTED",
            status_code=500,
        )
    return _db


def get_collection(name: str):
    return get_database()[name]
