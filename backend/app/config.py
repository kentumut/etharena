from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore")

    production: bool = False
    frontend_url: str = "http://localhost:3000"
    gemini_api_key: str | None = None
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_timeout: float = 5.0
    service_startup_retries: int = 20
    service_startup_backoff_seconds: float = 1.0


class EmbeddingSettings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore")

    embeddingSize: int = 768
    qdrantQuestionSearchLimit: int = 5
    qdrantQuestionSearchThreshold: float = 0.8
    embedding_model_id: str = "onnx-community/embeddinggemma-300m-ONNX"


app_settings = AppSettings()  # type:ignore
embedding_config = EmbeddingSettings()  # type:ignore
