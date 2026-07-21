from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    execution_time_ms: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseTool(ABC):
    name: str
    description: str
    version: str = "1.0.0"
    category: str = "general"
    required_permissions: list[str] = []
    enabled: bool = True

    @abstractmethod
    async def execute(self, parameters: dict[str, Any]) -> ToolResult:
        raise NotImplementedError

    def input_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}}

    def to_metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "category": self.category,
            "required_permissions": self.required_permissions,
            "enabled": self.enabled,
            "input_schema": self.input_schema(),
        }
