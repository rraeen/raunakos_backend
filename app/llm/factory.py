from app.config.settings import settings
from app.llm.kimi import KimiProvider
from app.utils.exceptions import AppError


def get_llm_provider():
    provider = settings.llm_provider.lower()
    if provider == "kimi":
        return KimiProvider()
    raise AppError(
        f"Unsupported LLM provider: {provider}",
        code="LLM_PROVIDER_UNSUPPORTED",
        status_code=500,
    )
