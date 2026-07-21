from typing import Any

from app.db.repositories.base import BaseRepository, new_id
from app.models.documents import MessageRole


class MessagesRepository(BaseRepository):
    collection_name = "messages"

    async def create(
        self,
        *,
        conversation_id: str,
        role: MessageRole | str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        role_value = role.value if isinstance(role, MessageRole) else role
        return await self.insert(
            {
                "message_id": new_id(),
                "conversation_id": conversation_id,
                "role": role_value,
                "content": content,
                "tool_calls": tool_calls or [],
            }
        )

    async def list_for_conversation(
        self,
        conversation_id: str,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        return await self.find_many(
            {"conversation_id": conversation_id},
            sort=[("timestamp", 1)],
            limit=limit,
        )


messages_repo = MessagesRepository()
