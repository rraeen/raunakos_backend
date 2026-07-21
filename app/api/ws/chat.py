import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.auth.jwt import decode_access_token
from app.auth.service import auth_service
from app.models.documents import EventType
from app.notifications import ws_registry
from app.runtime.context import RuntimeEvent
from app.runtime.engine import agent_runtime
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])


async def _authenticate_ws(websocket: WebSocket) -> dict[str, Any]:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401)
        raise WebSocketDisconnect(code=4401)
    payload = decode_access_token(token)
    user = await auth_service.get_user_by_id(str(payload["sub"]))
    return user


@router.websocket("/ws/chat")
async def ws_chat(websocket: WebSocket) -> None:
    await websocket.accept()
    user: dict[str, Any] | None = None
    user_id: str | None = None
    try:
        user = await _authenticate_ws(websocket)
        user_id = str(user["_id"])
        ws_registry.connect(user_id, websocket)
    except Exception:
        await websocket.close(code=4401)
        return

    await websocket.send_json({"type": "connected", "user_id": user_id})

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            if data.get("type") != "chat.message":
                await websocket.send_json({"type": "error", "message": "Unsupported message type"})
                continue

            message = data.get("message")
            conversation_id = data.get("conversation_id")
            if not message:
                await websocket.send_json({"type": "error", "message": "message is required"})
                continue

            await websocket.send_json({"type": "status", "state": "planning"})

            result = await agent_runtime.handle_event(
                RuntimeEvent(
                    event_type=EventType.USER_MESSAGE,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    message=message,
                )
            )

            text = result.response or ""
            chunk_size = 24
            for i in range(0, len(text), chunk_size):
                await websocket.send_json({"type": "token", "content": text[i : i + chunk_size]})

            await websocket.send_json(
                {
                    "type": "done",
                    "conversation_id": result.conversation_id,
                    "task_ids": result.task_ids,
                    "actions": result.actions,
                }
            )
    except WebSocketDisconnect:
        logger.info("ws_disconnected", user_id=user_id)
    except Exception as exc:
        logger.exception("ws_error", error=str(exc))
        try:
            await websocket.send_json({"type": "error", "message": str(exc)})
        except Exception:
            pass
    finally:
        if user_id:
            ws_registry.disconnect(user_id, websocket)
