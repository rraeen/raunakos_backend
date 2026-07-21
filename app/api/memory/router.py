from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.memory.service import memory_manager
from app.utils.responses import success_response

router = APIRouter(prefix="/memory", tags=["memory"])


class CreateMemoryRequest(BaseModel):
    content: str = Field(min_length=1)
    type: str = "long_term"
    importance_score: float = 0.5


@router.get("")
async def list_memory(user: dict = Depends(get_current_user)) -> dict:
    memories = await memory_manager.list_memories(str(user["_id"]))
    return success_response(memories)


@router.post("")
async def create_memory(
    payload: CreateMemoryRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    memory = await memory_manager.create_memory(
        user_id=str(user["_id"]),
        content=payload.content,
        memory_type=payload.type,
        importance_score=payload.importance_score,
    )
    return success_response(memory)


@router.delete("/{memory_id}")
async def delete_memory(memory_id: str, user: dict = Depends(get_current_user)) -> dict:
    await memory_manager.delete_memory(user_id=str(user["_id"]), memory_id=memory_id)
    return success_response({"deleted": True, "memory_id": memory_id})
