from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.chat.service import chat_service
from app.models.documents import EventType
from app.runtime.context import RuntimeEvent
from app.runtime.engine import agent_runtime
from app.utils.responses import success_response

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = None


@router.post("/message")
async def chat_message(
    payload: ChatMessageRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await agent_runtime.handle_event(
        RuntimeEvent(
            event_type=EventType.USER_MESSAGE,
            user_id=str(user["_id"]),
            conversation_id=payload.conversation_id,
            message=payload.message,
        )
    )
    return success_response(result.model_dump())


@router.get("/history/{conversation_id}")
async def chat_history(
    conversation_id: str,
    user: dict = Depends(get_current_user),
) -> dict:
    history = await chat_service.get_history_for_user(
        user_id=str(user["_id"]),
        conversation_id=conversation_id,
    )
    return success_response(history)
