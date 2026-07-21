from typing import Any

from app.db.repositories.conversations import conversations_repo
from app.db.repositories.messages import messages_repo
from app.models.documents import MessageRole
from app.utils.exceptions import NotFoundError


class ChatService:
    async def create_conversation(
        self,
        *,
        user_id: str,
        title: str = "New conversation",
    ) -> dict[str, Any]:
        return await conversations_repo.create(user_id=user_id, title=title)

    async def add_message(
        self,
        *,
        conversation_id: str,
        role: MessageRole | str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return await messages_repo.create(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
        )

    async def get_history_for_user(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> dict[str, Any]:
        conversation = await conversations_repo.get_by_conversation_id(conversation_id)
        if not conversation or conversation.get("user_id") != user_id:
            raise NotFoundError("Conversation not found", code="CONVERSATION_NOT_FOUND")
        messages = await messages_repo.list_for_conversation(conversation_id)
        return {"conversation": conversation, "messages": messages}


chat_service = ChatService()
