from datetime import datetime
from typing import Any
from uuid import uuid4

from app.db.client import get_collection


def new_id() -> str:
    return str(uuid4())


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    result = dict(doc)
    if "_id" in result:
        result["_id"] = str(result["_id"])
    return result


class BaseRepository:
    collection_name: str

    def collection(self):
        return get_collection(self.collection_name)

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        payload = dict(document)
        payload.pop("_id", None)
        now = datetime.utcnow()
        payload.setdefault("created_at", now)
        payload.setdefault("updated_at", now)
        timestamp_collections = {"messages", "events", "tool_logs"}
        if "timestamp" not in payload and self.collection_name in timestamp_collections:
            payload.setdefault("timestamp", now)
        result = await self.collection().insert_one(payload)
        payload["_id"] = str(result.inserted_id)
        return payload

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        return serialize_doc(await self.collection().find_one(query))

    async def find_many(
        self,
        query: dict[str, Any],
        *,
        sort: list[tuple[str, int]] | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> list[dict[str, Any]]:
        cursor = self.collection().find(query)
        if sort:
            cursor = cursor.sort(sort)
        cursor = cursor.skip(skip).limit(limit)
        return [serialize_doc(doc) async for doc in cursor]  # type: ignore[misc]

    async def update_one(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
        *,
        set_updated_at: bool = True,
    ) -> dict[str, Any] | None:
        payload = dict(update)
        if set_updated_at:
            payload["updated_at"] = datetime.utcnow()
        await self.collection().update_one(query, {"$set": payload})
        return await self.find_one(query)

    async def delete_one(self, query: dict[str, Any]) -> bool:
        result = await self.collection().delete_one(query)
        return result.deleted_count > 0

    async def count(self, query: dict[str, Any] | None = None) -> int:
        return await self.collection().count_documents(query or {})
