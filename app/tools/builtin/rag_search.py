from typing import Any

from app.rag.service import rag_service
from app.tools.base import BaseTool, ToolResult


class RagSearchTool(BaseTool):
    name = "rag_search"
    description = "Search the user's knowledge base using semantic embeddings."
    category = "knowledge"

    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "query": {"type": "string"},
                "top_k": {"type": "integer", "default": 3},
            },
            "required": ["user_id", "query"],
        }

    async def execute(self, parameters: dict[str, Any]) -> ToolResult:
        user_id = parameters.get("user_id")
        query = parameters.get("query")
        if not user_id or not query:
            return ToolResult(success=False, error="user_id and query are required")

        top_k = int(parameters.get("top_k") or 3)
        results = await rag_service.search(str(user_id), str(query), top_k=top_k)
        return ToolResult(
            success=True,
            data={"results": results, "count": len(results)},
        )
