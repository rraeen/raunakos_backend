import math
import re
from typing import Any

from app.db.repositories.knowledge import knowledge_repo
from app.rag.embeddings import embeddings_client
from app.utils.logging import get_logger

logger = get_logger(__name__)


def chunk_text(text: str, *, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = max(end - overlap, start + 1)
    return chunks


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2}


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b, strict=True):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


def _without_embedding(doc: dict[str, Any]) -> dict[str, Any]:
    cleaned = dict(doc)
    cleaned.pop("embedding", None)
    return cleaned


class RagService:
    async def ingest(
        self,
        *,
        user_id: str,
        title: str,
        content: str,
        source: str | None = None,
    ) -> list[dict[str, Any]]:
        chunks = chunk_text(content)
        if not chunks:
            return []

        vectors = await embeddings_client.embed_texts(chunks)
        docs: list[dict[str, Any]] = []
        for index, (chunk, embedding) in enumerate(zip(chunks, vectors, strict=True)):
            doc = await knowledge_repo.create(
                user_id=user_id,
                title=title,
                content=chunk,
                source=source,
                chunk_index=index,
                embedding=embedding,
                metadata={
                    "char_count": len(chunk),
                    "embedding_model": embeddings_client.model,
                    "embedding_dims": len(embedding),
                },
            )
            docs.append(_without_embedding(doc))

        logger.info(
            "knowledge_ingested",
            user_id=user_id,
            chunks=len(docs),
            model=embeddings_client.model,
        )
        return docs

    async def list_knowledge(self, user_id: str) -> list[dict[str, Any]]:
        docs = await knowledge_repo.list_for_user(user_id, limit=200)
        return [_without_embedding(doc) for doc in docs]

    async def delete(self, knowledge_id: str) -> None:
        from app.utils.exceptions import NotFoundError

        deleted = await knowledge_repo.delete_by_knowledge_id(knowledge_id)
        if not deleted:
            raise NotFoundError("Knowledge not found", code="KNOWLEDGE_NOT_FOUND")

    async def search(self, user_id: str, query: str, *, top_k: int = 3) -> list[dict[str, Any]]:
        docs = await knowledge_repo.list_for_user(user_id, limit=500)
        if not docs:
            return []

        embedded_docs = [d for d in docs if d.get("embedding")]
        if not embedded_docs:
            return self._keyword_search(docs, query, top_k=top_k)

        try:
            query_vector = await embeddings_client.embed_query(query)
        except Exception as exc:
            logger.warning("embedding_search_fallback", error=str(exc))
            return self._keyword_search(docs, query, top_k=top_k)

        scored: list[tuple[float, dict[str, Any]]] = []
        for doc in embedded_docs:
            score = cosine_similarity(query_vector, doc["embedding"])
            scored.append((score, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        results = []
        for score, doc in scored[:top_k]:
            item = _without_embedding(doc)
            item["score"] = round(score, 6)
            results.append(item)
        return results

    def _keyword_search(
        self,
        docs: list[dict[str, Any]],
        query: str,
        *,
        top_k: int,
    ) -> list[dict[str, Any]]:
        """Fallback when embeddings are missing or OpenAI is unavailable."""
        query_tokens = _tokenize(query)
        if not query_tokens:
            return [_without_embedding(d) for d in docs[:top_k]]

        scored: list[tuple[int, dict[str, Any]]] = []
        for doc in docs:
            tokens = _tokenize(doc.get("content", ""))
            score = len(query_tokens & tokens)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [_without_embedding(doc) for _, doc in scored[:top_k]]


rag_service = RagService()
