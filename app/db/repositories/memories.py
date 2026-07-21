from typing import Any

from app.db.repositories.base import BaseRepository, new_id
from app.models.documents import MemoryType


class MemoriesRepository(BaseRepository):
    collection_name = "memories"

    async def create(
        self,
        *,
        user_id: str,
        memory_type: MemoryType | str,
        content: str,
        importance_score: float = 0.5,
        embedding: list[float] | None = None,
    ) -> dict[str, Any]:
        type_value = memory_type.value if isinstance(memory_type, MemoryType) else memory_type
        return await self.insert(
            {
                "memory_id": new_id(),
                "user_id": user_id,
                "type": type_value,
                "content": content,
                "embedding": embedding,
                "importance_score": importance_score,
            }
        )

    async def list_for_user(
        self,
        user_id: str,
        *,
        memory_type: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        query: dict[str, Any] = {"user_id": user_id}
        if memory_type:
            query["type"] = memory_type
        return await self.find_many(
            query,
            sort=[("importance_score", -1), ("created_at", -1)],
            limit=limit,
        )

    async def delete_by_memory_id(self, memory_id: str, *, user_id: str) -> bool:
        return await self.delete_one({"memory_id": memory_id, "user_id": user_id})


memories_repo = MemoriesRepository()
