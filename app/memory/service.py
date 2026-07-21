from typing import Any

from app.db.repositories.memories import memories_repo
from app.models.documents import MemoryType
from app.utils.exceptions import NotFoundError


class MemoryManager:
    async def list_memories(
        self,
        user_id: str,
        *,
        memory_type: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        return await memories_repo.list_for_user(user_id, memory_type=memory_type, limit=limit)

    async def create_memory(
        self,
        *,
        user_id: str,
        content: str,
        memory_type: str = MemoryType.LONG_TERM.value,
        importance_score: float = 0.5,
    ) -> dict[str, Any]:
        return await memories_repo.create(
            user_id=user_id,
            memory_type=memory_type,
            content=content,
            importance_score=importance_score,
        )

    async def delete_memory(self, *, user_id: str, memory_id: str) -> None:
        deleted = await memories_repo.delete_by_memory_id(memory_id, user_id=user_id)
        if not deleted:
            raise NotFoundError("Memory not found", code="MEMORY_NOT_FOUND")

    async def promote_from_message(self, user_id: str, message: str) -> dict[str, Any] | None:
        text = message.strip()
        if len(text) < 20:
            return None
        markers = ("my name is", "i prefer", "i like", "remember that", "always")
        lowered = text.lower()
        if not any(m in lowered for m in markers):
            return None
        return await self.create_memory(
            user_id=user_id,
            content=text,
            memory_type=MemoryType.LONG_TERM.value,
            importance_score=0.8,
        )


memory_manager = MemoryManager()
