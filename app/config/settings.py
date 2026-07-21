from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AgentRuntime"
    env: str = "development"
    log_level: str = "INFO"

    jwt_secret: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    mongodb_uri: str = ""
    database_name: str = "agent_runtime"

    kimi_api_key: str = ""
    # platform.kimi.ai keys -> https://api.moonshot.ai/v1
    # platform.moonshot.cn keys -> https://api.moonshot.cn/v1
    kimi_base_url: str = "https://api.moonshot.ai/v1"
    kimi_model: str = "kimi-k2.6"
    llm_provider: str = "kimi"

    scheduler_poll_seconds: int = 30
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    embedding_provider: str = "minilm"
    embedding_model: str = "all-MiniLM-L6-v2"
    task_max_retries: int = 3

    firebase_credentials_path: str = "./firebase-credentials.json"
    firebase_enabled: bool = True


settings = Settings()
