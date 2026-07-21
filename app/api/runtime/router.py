from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.models.documents import EventType
from app.runtime.context import RuntimeEvent
from app.runtime.engine import agent_runtime
from app.utils.responses import success_response

router = APIRouter(prefix="/runtime", tags=["runtime"])


class WakeupRequest(BaseModel):
    message: str | None = "Manual runtime wakeup"
    conversation_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


@router.get("/status")
async def runtime_status() -> dict:
    return success_response(agent_runtime.status())


@router.post("/wakeup")
async def runtime_wakeup(
    payload: WakeupRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await agent_runtime.handle_event(
        RuntimeEvent(
            event_type=EventType.MANUAL_WAKE,
            user_id=str(user["_id"]),
            conversation_id=payload.conversation_id,
            message=payload.message,
            payload=payload.payload,
        )
    )
    return success_response(result.model_dump())


@router.post("/reload")
async def runtime_reload() -> dict:
    return success_response(
        {
            "reloaded": True,
            "at": datetime.utcnow().isoformat(),
        }
    )
