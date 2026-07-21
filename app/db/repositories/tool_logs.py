from typing import Any

from app.db.repositories.base import BaseRepository


class ToolLogsRepository(BaseRepository):
    collection_name = "tool_logs"

    async def create(
        self,
        *,
        tool_name: str,
        parameters: dict[str, Any] | None = None,
        response: dict[str, Any] | None = None,
        duration_ms: float = 0.0,
        success: bool = True,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.insert(
            {
                "tool_name": tool_name,
                "user_id": user_id,
                "parameters": parameters or {},
                "response": response or {},
                "duration_ms": duration_ms,
                "success": success,
            }
        )


tool_logs_repo = ToolLogsRepository()
