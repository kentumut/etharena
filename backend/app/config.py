from pydantic_settings import BaseSettings


class EmbeddingSettings(BaseSettings):
    embeddingSize: int = 768
    qdrantQuestionSearchLimit: int = 10
    qdrantQuestionSearchThreshold: float = 0.8


embedding_config = EmbeddingSettings()  # type:ignore
