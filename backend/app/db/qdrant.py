from qdrant_client import QdrantClient
from qdrant_client.models import (
    PointStruct,
    VectorParams,
    Distance,
    PointIdsList,
)


from ..config import embedding_config
from ..schemas import QuestionResponse

client = QdrantClient(host="qdrant", port=6333)

COLLECTION_NAME = f"questions_{embedding_config.embeddingSize}"


def initialize():
    if client.collection_exists(COLLECTION_NAME):
        return
    _ = client.create_collection(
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
    ignore_ids: set[str] | None = None,
):
    results = client.search(
        collection_name=f"questions_{embedding_config.embeddingSize}",
        query_vector=query,
        limit=limit,
        score_threshold=threshold,
    )

    if ignore_ids:
        results = [point for point in results if point.id not in ignore_ids]

    try:
        return [
            (QuestionResponse.from_qdrant_payload(point.payload or {}), point.score)
            for point in results
        ]
    except:
        return [
            (QuestionResponse.model_validate(point.payload), point.score)
            for point in results
        ]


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


def get_questions_by_id(ids: list[str]):
    result = client.retrieve(collection_name=COLLECTION_NAME, ids=ids)
    return [QuestionResponse.model_validate(item.payload) for item in result]


def delete_question_by_id(ids: list[str]):
    _ = client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=PointIdsList(points=[str(i) for i in ids]),
    )
