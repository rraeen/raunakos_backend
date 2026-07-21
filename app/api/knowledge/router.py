from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.rag.service import rag_service
from app.utils.responses import success_response

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class UploadKnowledgeRequest(BaseModel):
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    source: str | None = None


@router.post("/upload")
async def upload_knowledge(
    payload: UploadKnowledgeRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    docs = await rag_service.ingest(
        user_id=str(user["_id"]),
        title=payload.title,
        content=payload.content,
        source=payload.source,
    )
    return success_response({"chunks": len(docs), "items": docs})


@router.get("")
async def list_knowledge(user: dict = Depends(get_current_user)) -> dict:
    items = await rag_service.list_knowledge(str(user["_id"]))
    return success_response(items)


@router.delete("/{knowledge_id}")
async def delete_knowledge(knowledge_id: str, user: dict = Depends(get_current_user)) -> dict:
    await rag_service.delete(knowledge_id)
    return success_response({"deleted": True, "knowledge_id": knowledge_id})
