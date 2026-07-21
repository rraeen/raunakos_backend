from datetime import UTC, datetime, timedelta
from typing import Any

from app.db.repositories.tasks import tasks_repo
from app.models.documents import TaskStatus
from app.scheduler.apscheduler_backend import schedule_task_wakeup
from app.utils.exceptions import NotFoundError


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class TaskService:
    async def create_task(
        self,
        *,
        user_id: str,
        task_type: str,
        wake_at: datetime,
        prompt: str = "",
        conversation_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        wake_at = _ensure_utc(wake_at)
        task = await tasks_repo.create(
            user_id=user_id,
            task_type=task_type,
            wake_at=wake_at,
            prompt=prompt,
            conversation_id=conversation_id,
            metadata=metadata,
        )
        schedule_task_wakeup(task["task_id"], wake_at)
        return task

    async def list_tasks(self, user_id: str) -> list[dict[str, Any]]:
        return await tasks_repo.list_for_user(user_id)

    async def get_task(self, task_id: str) -> dict[str, Any]:
        task = await tasks_repo.get_by_task_id(task_id)
        if not task:
            raise NotFoundError("Task not found", code="TASK_NOT_FOUND")
        return task

    async def get_task_for_user(self, task_id: str, user_id: str) -> dict[str, Any]:
        task = await self.get_task(task_id)
        if task.get("user_id") != user_id:
            raise NotFoundError("Task not found", code="TASK_NOT_FOUND")
        return task

    async def update_task(self, task_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        allowed_keys = {"prompt", "wake_at", "status", "metadata", "priority"}
        allowed = {k: v for k, v in updates.items() if k in allowed_keys}
        if "wake_at" in allowed and allowed["wake_at"] is not None:
            allowed["wake_at"] = _ensure_utc(allowed["wake_at"])
        task = await tasks_repo.update_one({"task_id": task_id}, allowed)
        if not task:
            raise NotFoundError("Task not found", code="TASK_NOT_FOUND")
        if "wake_at" in allowed and allowed["wake_at"]:
            schedule_task_wakeup(task_id, allowed["wake_at"])
        return task

    async def update_task_for_user(
        self,
        task_id: str,
        user_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        await self.get_task_for_user(task_id, user_id)
        return await self.update_task(task_id, updates)

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        task = await tasks_repo.update_status(task_id, TaskStatus.CANCELLED)
        if not task:
            raise NotFoundError("Task not found", code="TASK_NOT_FOUND")
        return task

    async def cancel_task_for_user(self, task_id: str, user_id: str) -> dict[str, Any]:
        await self.get_task_for_user(task_id, user_id)
        return await self.cancel_task(task_id)

    async def mark_completed(self, task_id: str) -> dict[str, Any] | None:
        return await tasks_repo.update_status(task_id, TaskStatus.COMPLETED)

    async def mark_failed(self, task_id: str, *, error: str | None = None) -> dict[str, Any] | None:
        task = await tasks_repo.get_by_task_id(task_id)
        metadata = dict((task or {}).get("metadata") or {})
        if error:
            metadata["last_error"] = error
        return await tasks_repo.update_status(
            task_id,
            TaskStatus.FAILED,
            metadata=metadata,
        )

    async def schedule_retry(
        self,
        task_id: str,
        *,
        retry_count: int,
        delay_seconds: int = 60,
    ) -> dict[str, Any] | None:
        wake_at = datetime.now(UTC) + timedelta(seconds=delay_seconds)
        task = await tasks_repo.update_status(
            task_id,
            TaskStatus.SCHEDULED,
            retry_count=retry_count,
            wake_at=wake_at,
        )
        if task:
            schedule_task_wakeup(task_id, wake_at)
        return task


task_service = TaskService()
