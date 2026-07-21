from typing import Any

from app.tools.base import BaseTool, ToolResult


class EchoTool(BaseTool):
    name = "echo"
    description = "Echo back input for development checks."
    category = "utility"

    async def execute(self, parameters: dict[str, Any]) -> ToolResult:
        return ToolResult(success=True, data={"echo": parameters})
