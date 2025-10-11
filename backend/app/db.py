from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

from .schemas import QuestionResponse

client = QdrantClient(host="qdrant", port=6333)

# EMBEDDING_SIZE = 1024  # BAAI/bge-large-en-v1.5
EMBEDDING_SIZE = 768  # gemmaembedding
QUESTION_SEARCH_LIMIT = 10
QUESTION_SEARCH_THRESHOLD = 0.8  # Cosine


def initialize():
    if client.collection_exists(f"questions_{EMBEDDING_SIZE}"):
        return
    client.create_collection(
        collection_name=f"questions_{EMBEDDING_SIZE}",
        vectors_config=VectorParams(size=EMBEDDING_SIZE, distance=Distance.COSINE),
    )


def close():
    client.close()


def get_questions(
    query: list[float],
    *,
    limit: int = QUESTION_SEARCH_LIMIT,
    threshold: float = QUESTION_SEARCH_THRESHOLD,
):
    results = client.search(
        collection_name="questions",
        query_vector=query,
        limit=limit,
        score_threshold=threshold,
    )
    return [QuestionResponse.model_validate(point.payload) for point in results]


def put_questions(questions: list[QuestionResponse], embeddings: list[list[float]]):
    client.upsert(
        collection_name="questions",
        points=[
            PointStruct(
                id=str(question.id),
                vector=embedding,
                payload=question.model_dump(),
            )
            for question, embedding in zip(questions, embeddings, strict=True)
        ],
    )
