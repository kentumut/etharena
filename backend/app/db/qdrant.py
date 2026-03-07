from __future__ import annotations

import time

from qdrant_client import QdrantClient
from qdrant_client.models import (
    PointStruct,
    VectorParams,
    Distance,
    PointIdsList,
)


from ..config import app_settings, embedding_config
from ..schemas import QuestionResponse

client: QdrantClient | None = None

COLLECTION_NAME = f"questions_{embedding_config.embeddingSize}"


def get_client() -> QdrantClient:
    global client
    if client is None:
        client = QdrantClient(
            host=app_settings.qdrant_host,
            port=app_settings.qdrant_port,
            timeout=app_settings.qdrant_timeout,
            check_compatibility=False,
        )
    return client


def initialize():
    qdrant = get_client()
    last_error: Exception | None = None

    for attempt in range(1, app_settings.service_startup_retries + 1):
        try:
            if qdrant.collection_exists(COLLECTION_NAME):
                return
            qdrant.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=embedding_config.embeddingSize, distance=Distance.COSINE
                ),
            )
            return
        except Exception as exc:
            last_error = exc
            if attempt == app_settings.service_startup_retries:
                break
            time.sleep(app_settings.service_startup_backoff_seconds)

    if last_error is not None:
        raise RuntimeError("Failed to initialize Qdrant") from last_error


def close():
    global client
    if client is not None:
        client.close()
        client = None


def get_questions(
    query: list[float],
    *,
    limit: int = embedding_config.qdrantQuestionSearchLimit,
    threshold: float = embedding_config.qdrantQuestionSearchThreshold,
    ignore_ids: set[str] | None = None,
):
    results = get_client().search(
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
    get_client().upsert(
        collection_name=f"questions_{embedding_config.embeddingSize}",
        points=[
            PointStruct(
                id=str(question.id),
                vector=embedding,
                payload=question.model_dump(),
            )
            for question, embedding in zip(questions, embeddings)
        ],
    )


def get_questions_by_id(ids: list[str]):
    result = get_client().retrieve(collection_name=COLLECTION_NAME, ids=ids)
    return [QuestionResponse.model_validate(item.payload) for item in result]


def delete_question_by_id(ids: list[str]):
    _ = get_client().delete(
        collection_name=COLLECTION_NAME,
        points_selector=PointIdsList(points=[str(i) for i in ids]),
    )
