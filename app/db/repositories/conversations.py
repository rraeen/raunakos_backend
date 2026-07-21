from typing import Any

from app.db.repositories.base import BaseRepository, new_id
from app.models.documents import ConversationStatus


class ConversationsRepository(BaseRepository):
    collection_name = "conversations"

    async def create(
        self,
        *,
        user_id: str,
        title: str = "New conversation",
    ) -> dict[str, Any]:
        return await self.insert(
            {
                "conversation_id": new_id(),
                "user_id": user_id,
                "title": title,
                "status": ConversationStatus.ACTIVE.value,
            }
        )

    async def get_by_conversation_id(self, conversation_id: str) -> dict[str, Any] | None:
        return await self.find_one({"conversation_id": conversation_id})

    async def list_for_user(self, user_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return await self.find_many(
            {"user_id": user_id},
            sort=[("updated_at", -1)],
            limit=limit,
        )


conversations_repo = ConversationsRepository()
