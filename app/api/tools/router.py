from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.tools.manager import tool_manager
from app.tools.registry import tool_registry
from app.utils.responses import success_response

router = APIRouter(prefix="/tools", tags=["tools"])


class ExecuteToolRequest(BaseModel):
    parameters: dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_tools(user: dict = Depends(get_current_user)) -> dict:
    return success_response(tool_registry.list_metadata())


@router.post("/{tool_name}/execute")
async def execute_tool(
    tool_name: str,
    payload: ExecuteToolRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    params = dict(payload.parameters)
    params.setdefault("user_id", str(user["_id"]))
    result = await tool_manager.execute(tool_name, params, user_id=str(user["_id"]))
    return success_response(result.model_dump())
