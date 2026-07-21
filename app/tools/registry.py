from app.tools.base import BaseTool
from app.utils.exceptions import NotFoundError


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        tool = self._tools.get(name)
        if tool is None or not tool.enabled:
            raise NotFoundError(f"Tool not found: {name}", code="TOOL_NOT_FOUND")
        return tool

    def list_tools(self) -> list[BaseTool]:
        return [t for t in self._tools.values() if t.enabled]

    def list_names(self) -> list[str]:
        return [t.name for t in self.list_tools()]

    def list_metadata(self) -> list[dict]:
        return [t.to_metadata() for t in self.list_tools()]


tool_registry = ToolRegistry()
