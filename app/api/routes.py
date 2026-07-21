from fastapi import APIRouter

from app.api.auth.router import router as auth_router
from app.api.chat.router import router as chat_router
from app.api.devices.router import router as devices_router
from app.api.health import HealthResponse
from app.api.knowledge.router import router as knowledge_router
from app.api.memory.router import router as memory_router
from app.api.notifications.router import router as notifications_router
from app.api.runtime.router import router as runtime_router
from app.api.tasks.router import router as tasks_router
from app.api.tools.router import router as tools_router
from app.api.users.router import router as users_router
from app.api.ws.chat import router as ws_router
from app.utils.responses import success_response

router = APIRouter()
api_router = APIRouter(prefix="/api")

api_router.include_router(auth_router)
api_router.include_router(chat_router)
api_router.include_router(devices_router)
api_router.include_router(notifications_router)
api_router.include_router(tasks_router)
api_router.include_router(memory_router)
api_router.include_router(knowledge_router)
api_router.include_router(tools_router)
api_router.include_router(runtime_router)
api_router.include_router(users_router)

router.include_router(api_router)
router.include_router(ws_router)


@router.get("/health")
async def health() -> dict:
    return success_response(HealthResponse(status="ok").model_dump())
