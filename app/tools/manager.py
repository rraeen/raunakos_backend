import time
from typing import Any

from app.db.repositories.tool_logs import tool_logs_repo
from app.tools.base import ToolResult
from app.tools.registry import tool_registry
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ToolManager:
    async def execute(
        self,
        tool_name: str,
        parameters: dict[str, Any] | None = None,
        *,
        user_id: str | None = None,
    ) -> ToolResult:
        parameters = parameters or {}
        tool = tool_registry.get(tool_name)
        started = time.perf_counter()
        try:
            result = await tool.execute(parameters)
        except Exception as exc:
            duration = (time.perf_counter() - started) * 1000
            result = ToolResult(success=False, error=str(exc), execution_time_ms=duration)
            logger.exception("tool_failed", tool=tool_name, error=str(exc))

        if result.execution_time_ms <= 0:
            result.execution_time_ms = (time.perf_counter() - started) * 1000

        await tool_logs_repo.create(
            tool_name=tool_name,
            parameters=parameters,
            response=result.model_dump(),
            duration_ms=result.execution_time_ms,
            success=result.success,
            user_id=user_id,
        )
        return result


tool_manager = ToolManager()
