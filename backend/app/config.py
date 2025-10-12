from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    production: bool = False
    frontend_url: str = "http://localhost:3000"  # Should match the


class EmbeddingSettings(BaseSettings):
    embeddingSize: int = 768
    qdrantQuestionSearchLimit: int = 5
    qdrantQuestionSearchThreshold: float = 0.8


app_settings = AppSettings()  # type:ignore
embedding_config = EmbeddingSettings()  # type:ignore
