from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.scheduler.service import task_service
from app.utils.responses import success_response

router = APIRouter(prefix="/tasks", tags=["tasks"])


class CreateTaskRequest(BaseModel):
    task_type: str = "reminder"
    wake_at: datetime
    prompt: str = ""
    conversation_id: str | None = None
    metadata: dict = Field(default_factory=dict)


class UpdateTaskRequest(BaseModel):
    prompt: str | None = None
    wake_at: datetime | None = None
    status: str | None = None
    priority: int | None = None
    metadata: dict | None = None


@router.post("")
async def create_task(payload: CreateTaskRequest, user: dict = Depends(get_current_user)) -> dict:
    task = await task_service.create_task(
        user_id=str(user["_id"]),
        task_type=payload.task_type,
        wake_at=payload.wake_at,
        prompt=payload.prompt,
        conversation_id=payload.conversation_id,
        metadata=payload.metadata,
    )
    return success_response(task)


@router.get("")
async def list_tasks(user: dict = Depends(get_current_user)) -> dict:
    tasks = await task_service.list_tasks(str(user["_id"]))
    return success_response(tasks)


@router.get("/{task_id}")
async def get_task(task_id: str, user: dict = Depends(get_current_user)) -> dict:
    task = await task_service.get_task_for_user(task_id, str(user["_id"]))
    return success_response(task)


@router.patch("/{task_id}")
async def update_task(
    task_id: str,
    payload: UpdateTaskRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_none=True)
    task = await task_service.update_task_for_user(task_id, str(user["_id"]), updates)
    return success_response(task)


@router.delete("/{task_id}")
async def delete_task(task_id: str, user: dict = Depends(get_current_user)) -> dict:
    task = await task_service.cancel_task_for_user(task_id, str(user["_id"]))
    return success_response(task)
