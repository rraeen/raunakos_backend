import re
from datetime import UTC, datetime, timedelta
from typing import Any

from app.db.repositories.tasks import tasks_repo
from app.scheduler.apscheduler_backend import schedule_task_wakeup
from app.tools.base import BaseTool, ToolResult


def _parse_delay_minutes(raw_message: str) -> int:
    text = raw_message.lower()
    match = re.search(r"(\d+)\s*(minute|minutes|min|mins)", text)
    if match:
        return int(match.group(1))
    match = re.search(r"(\d+)\s*(hour|hours|hr|hrs)", text)
    if match:
        return int(match.group(1)) * 60
    match = re.search(r"after\s+(\d+)", text)
    if match:
        return int(match.group(1))
    return 10


class ReminderTool(BaseTool):
    name = "reminder"
    description = "Create a reminder task for the user after a delay."
    category = "productivity"

    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "raw_message": {"type": "string"},
                "minutes": {"type": "integer"},
                "prompt": {"type": "string"},
                "conversation_id": {"type": "string"},
            },
            "required": ["user_id"],
        }

    async def execute(self, parameters: dict[str, Any]) -> ToolResult:
        user_id = parameters.get("user_id")
        if not user_id:
            return ToolResult(success=False, error="user_id is required")

        raw_message = parameters.get("raw_message") or parameters.get("prompt") or "Reminder"
        minutes = int(parameters.get("minutes") or _parse_delay_minutes(raw_message))
        wake_at = datetime.now(UTC) + timedelta(minutes=minutes)

        task = await tasks_repo.create(
            user_id=user_id,
            task_type="reminder",
            wake_at=wake_at,
            prompt=raw_message,
            conversation_id=parameters.get("conversation_id"),
            metadata={"minutes": minutes, "delivery_text": raw_message},
        )

        try:
            schedule_task_wakeup(task["task_id"], wake_at)
        except Exception:
            pass

        return ToolResult(
            success=True,
            data={
                "task_id": task["task_id"],
                "wake_at": wake_at.isoformat(),
                "minutes": minutes,
                "prompt": raw_message,
            },
        )
