from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.tools.base import BaseTool, ToolResult


class DateTimeTool(BaseTool):
    name = "datetime"
    description = "Return the current date and time, optionally for a timezone."
    category = "utility"

    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "timezone": {"type": "string", "description": "IANA timezone, e.g. Asia/Kolkata"},
            },
        }

    async def execute(self, parameters: dict[str, Any]) -> ToolResult:
        tz_name = parameters.get("timezone") or "UTC"
        try:
            now = datetime.now(ZoneInfo(tz_name))
        except Exception:
            now = datetime.utcnow()
            tz_name = "UTC"
        return ToolResult(
            success=True,
            data={
                "timezone": tz_name,
                "iso": now.isoformat(),
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M:%S"),
            },
        )
