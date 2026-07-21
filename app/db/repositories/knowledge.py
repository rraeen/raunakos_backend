from typing import Any

from app.db.repositories.base import BaseRepository, new_id


class KnowledgeRepository(BaseRepository):
    collection_name = "knowledge"

    async def create(
        self,
        *,
        user_id: str,
        title: str,
        content: str,
        source: str | None = None,
        chunk_index: int = 0,
        embedding: list[float] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self.insert(
            {
                "knowledge_id": new_id(),
                "user_id": user_id,
                "title": title,
                "content": content,
                "source": source,
                "chunk_index": chunk_index,
                "embedding": embedding,
                "metadata": metadata or {},
            }
        )

    async def list_for_user(self, user_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return await self.find_many(
            {"user_id": user_id},
            sort=[("created_at", -1)],
            limit=limit,
        )

    async def delete_by_knowledge_id(self, knowledge_id: str) -> bool:
        return await self.delete_one({"knowledge_id": knowledge_id})


knowledge_repo = KnowledgeRepository()
