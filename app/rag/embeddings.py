import asyncio
from functools import lru_cache

from app.config.settings import settings
from app.utils.exceptions import AppError
from app.utils.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise AppError(
            "sentence-transformers is not installed. Run: pip install sentence-transformers",
            code="EMBEDDING_DEPENDENCY_MISSING",
            status_code=500,
        ) from exc

    model_name = settings.embedding_model
    logger.info("loading_embedding_model", model=model_name)
    return SentenceTransformer(model_name)


class MiniLMEmbeddings:
    """Local embeddings via sentence-transformers (default: all-MiniLM-L6-v2)."""

    def __init__(self) -> None:
        self.model = settings.embedding_model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        def _encode() -> list[list[float]]:
            model = _load_model()
            vectors = model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return [vector.tolist() for vector in vectors]

        try:
            return await asyncio.to_thread(_encode)
        except AppError:
            raise
        except Exception as exc:
            logger.exception("minilm_embedding_error", error=str(exc))
            raise AppError(
                f"MiniLM embedding error: {exc}",
                code="EMBEDDING_PROVIDER_ERROR",
                status_code=502,
            ) from exc

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self.embed_texts([text])
        return vectors[0]


embeddings_client = MiniLMEmbeddings()
