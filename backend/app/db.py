from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

from .config import embedding_config
from .schemas import QuestionResponse

client = QdrantClient(host="qdrant", port=6333)


def initialize():
    if client.collection_exists(f"questions_{embedding_config.embeddingSize}"):
        return
    client.create_collection(
        collection_name=f"questions_{embedding_config.embeddingSize}",
        vectors_config=VectorParams(
            size=embedding_config.embeddingSize, distance=Distance.COSINE
        ),
    )


def close():
    client.close()


def get_questions(
    query: list[float],
    *,
    limit: int = embedding_config.qdrantQuestionSearchLimit,
    threshold: float = embedding_config.qdrantQuestionSearchThreshold,
):
    results = client.search(
        collection_name=f"questions_{embedding_config.embeddingSize}",
        query_vector=query,
        limit=limit,
        score_threshold=threshold,
    )
    return [QuestionResponse.model_validate(point.payload) for point in results]


def put_questions(questions: list[QuestionResponse], embeddings: list[list[float]]):
    client.upsert(
        collection_name=f"questions_{embedding_config.embeddingSize}",
        points=[
            PointStruct(
                id=str(question.id),
                vector=embedding,
                payload=question.model_dump(),
            )
            for question, embedding in zip(questions, embeddings, strict=True)
        ],
    )
