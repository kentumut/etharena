#!/usr/bin/env python3
"""
End-to-end utility that
1. walks a local exam export and merges each `question.json` with its `answer.json`,
2. flattens questions plus their sub-questions into standalone records,
3. embeds only the question content (answers excluded) using a locally managed ONNX model
   that prefers CUDA or Apple Core ML acceleration when available, and
4. writes both embeddings and enriched metadata into a Qdrant collection.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Sequence, Tuple
from uuid import UUID, uuid5

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams
except ImportError as exc:  # pragma: no cover - optional dependency
    raise SystemExit(
        "Missing dependency 'qdrant-client'. Install it with 'pip install qdrant-client'."
    ) from exc

from backend.app.config import embedding_config
from scripts.data.parse_answers import iter_merged_questions


DEFAULT_MODEL_ID = "onnx-community/embeddinggemma-300m-ONNX"
EMBEDDING_MODEL_ID = DEFAULT_MODEL_ID
_EMBEDDING_SESSION: ort.InferenceSession | None = None
_EMBEDDING_TOKENIZER: AutoTokenizer | None = None
_EMBEDDING_PROVIDERS: List[str] = []
global USE_CUDA
USE_CUDA = True


def _ensure_embedding_session(model_id: str | None = None) -> None:
    """Load the ONNX embedding model and tokenizer, preferring CoreML acceleration."""
    global USE_CUDA
    global \
        EMBEDDING_MODEL_ID, \
        _EMBEDDING_SESSION, \
        _EMBEDDING_TOKENIZER, \
        _EMBEDDING_PROVIDERS

    target_model = model_id or EMBEDDING_MODEL_ID or DEFAULT_MODEL_ID
    if EMBEDDING_MODEL_ID != target_model:
        EMBEDDING_MODEL_ID = target_model
        _EMBEDDING_SESSION = None
        _EMBEDDING_TOKENIZER = None

    if _EMBEDDING_SESSION is not None and _EMBEDDING_TOKENIZER is not None:
        return

    model_path = hf_hub_download(target_model, subfolder="onnx", filename="model.onnx")
    hf_hub_download(target_model, subfolder="onnx", filename="model.onnx_data")

    sess_options = ort.SessionOptions()
    try:
        sess_options.add_session_config_entry(
            "gpu_mem_limit", str(40 * 1024 * 1024 * 1024)
        )
    except AttributeError:
        pass
    sess_options.enable_mem_pattern = False
    sess_options.enable_mem_reuse = False

    providers: List[str] = []
    try:
        available = set(ort.get_available_providers())
    except AttributeError:
        available = set()
    if USE_CUDA and "CUDAExecutionProvider" in available:
        providers.append("CUDAExecutionProvider")
    if "CoreMLExecutionProvider" in available:
        providers.append("CoreMLExecutionProvider")
    providers.append("CPUExecutionProvider")

    try:
        session = ort.InferenceSession(
            model_path, sess_options=sess_options, providers=providers
        )
    except Exception:
        session = ort.InferenceSession(model_path, sess_options=sess_options)

    tokenizer = AutoTokenizer.from_pretrained(target_model)

    _EMBEDDING_SESSION = session
    _EMBEDDING_TOKENIZER = tokenizer
    EMBEDDING_MODEL_ID = target_model
    _EMBEDDING_PROVIDERS = providers


def embed_strings(items: List[str]) -> List[List[float]]:
    """Embed strings using the locally loaded ONNX model."""
    global USE_CUDA
    _ensure_embedding_session()
    assert _EMBEDDING_SESSION is not None
    assert _EMBEDDING_TOKENIZER is not None

    encoded = _EMBEDDING_TOKENIZER(items, padding=True, return_tensors="np")
    try:
        outputs = _EMBEDDING_SESSION.run(None, encoded.data)
    except Exception:
        if "CUDAExecutionProvider" in _EMBEDDING_PROVIDERS and USE_CUDA:
            print("CUDA execution failed, retrying on CPU/CoreML.", file=sys.stderr)
            USE_CUDA = False
            _ensure_embedding_session()
            assert _EMBEDDING_SESSION is not None
            outputs = _EMBEDDING_SESSION.run(None, encoded.data)
        else:
            raise
    if len(outputs) == 2:
        _, embeddings = outputs
    else:
        embeddings = outputs[0]
    if isinstance(embeddings, np.ndarray):
        return embeddings.tolist()
    return np.asarray(embeddings).tolist()


def _embedding_initializer(model_id: str, use_cuda: bool) -> None:
    """Initializer for multiprocessing workers to load the embedding session."""
    global USE_CUDA
    USE_CUDA = use_cuda
    _ensure_embedding_session(model_id)


@dataclass
class QuestionRecord:
    """Transient representation of a Qdrant point."""

    identifier: str
    embedding_text: str
    payload: dict


RECORD_NAMESPACE = UUID("e2c1d8de-1c5c-4e35-9ec1-4c4819f779f8")


def chunked(
    items: Sequence[QuestionRecord], size: int
) -> Iterator[Sequence[QuestionRecord]]:
    """Yield fixed-size slices from the given sequence."""
    for start in range(0, len(items), size):
        yield items[start : start + size]


def sanitize_question_for_embedding(node: object) -> object:
    """Drop validated answer artifacts from the structure before embedding."""
    if isinstance(node, dict):
        return {
            key: sanitize_question_for_embedding(value)
            for key, value in node.items()
            if key not in {"validated_answer", "final_answer_text"}
        }
    if isinstance(node, list):
        return [sanitize_question_for_embedding(item) for item in node]
    return node


def extract_final_answer_text(validated_answer: object) -> str | None:
    """Extract a human-readable text from the validated answer payload."""
    texts: List[str] = []

    def add(text: object) -> None:
        if isinstance(text, str):
            stripped = text.strip()
            if stripped:
                texts.append(stripped)

    if isinstance(validated_answer, str):
        add(validated_answer)
    elif isinstance(validated_answer, dict):
        add(validated_answer.get("text"))
        value = validated_answer.get("value")
        if isinstance(value, dict):
            add(value.get("text"))
            answers = value.get("answers")
            if isinstance(answers, list):
                for item in answers:
                    if isinstance(item, dict):
                        add(item.get("text"))
                    else:
                        add(item)
            comments = value.get("comments")
            if isinstance(comments, list):
                for comment in comments:
                    if isinstance(comment, dict):
                        add(comment.get("text"))
                    else:
                        add(comment)
        else:
            add(value)
    if not texts:
        return None
    unique: List[str] = []
    seen = set()
    for text in texts:
        if text not in seen:
            seen.add(text)
            unique.append(text)
    return "\n\n".join(unique)


def render_progress(processed: int, total: int, *, width: int = 40) -> None:
    """Render a simple textual progress bar."""
    if total <= 0:
        return
    fraction = min(max(processed / total, 0.0), 1.0)
    filled = int(round(width * fraction))
    bar = "#" * filled + "-" * (width - filled)
    end = "\n" if processed >= total else ""
    print(
        f"\rProgress [{bar}] {processed}/{total}", end=end, file=sys.stderr, flush=True
    )


def iter_question_nodes(
    question: dict, inherited_answer: object = None, path: str = ""
) -> Iterator[Tuple[dict, object, str]]:
    """Depth-first traversal over a question dict and all its sub-questions."""
    current_answer = (
        question.get("validated_answer", inherited_answer)
        if isinstance(question, dict)
        else inherited_answer
    )
    yield question, current_answer, path
    sub_questions = (
        question.get("sub_questions") if isinstance(question, dict) else None
    )
    if isinstance(sub_questions, list):
        for idx, child in enumerate(sub_questions):
            if isinstance(child, dict):
                child_path = f"{path}.{idx}" if path else str(idx)
                yield from iter_question_nodes(child, current_answer, child_path)


def _embed_texts(texts: List[str]) -> List[List[float]]:
    """Wrapper for embedding strings."""
    return embed_strings(texts)


def build_records(root: Path) -> List[QuestionRecord]:
    """Parse every question file under `root` and return the flattened question records."""
    records: list[QuestionRecord] = []
    for merged in iter_merged_questions(root):
        question_path = merged.question_path
        relative_path = question_path.relative_to(root)
        questions = merged.payload.get("questions")
        if not isinstance(questions, list) or not questions:
            continue
        for question_index, question in enumerate(questions):
            root_path_token = str(question_index)
            for node, validated_answer, node_path in iter_question_nodes(
                question, path=root_path_token
            ):
                question_entry = deepcopy(node)
                final_answer_text = extract_final_answer_text(validated_answer)
                embedding_source = sanitize_question_for_embedding(question_entry)
                embedding_text = json.dumps(
                    embedding_source, ensure_ascii=False, sort_keys=True
                )
                if not embedding_text.strip():
                    continue
                record_id_source = (
                    f"{relative_path}:{node_path}:{question_entry.get('id') or ''}"
                )
                record_identifier = uuid5(RECORD_NAMESPACE, record_id_source).hex
                payload = {
                    "source_file": str(relative_path),
                    "question_id": question_entry.get("id"),
                    "question_type": question_entry.get("type"),
                    "points": question_entry.get("points"),
                    "question_json": question_entry,
                    "validated_answer": validated_answer,
                    "final_answer_text": final_answer_text,
                    "embedding_model": EMBEDDING_MODEL_ID,
                }
                records.append(
                    QuestionRecord(
                        identifier=record_identifier,
                        embedding_text=embedding_text,
                        payload=payload,
                    )
                )
    return records


def ensure_collection(
    client: QdrantClient, *, collection: str, vector_size: int, recreate: bool
) -> None:
    """Create the target collection if needed."""
    if client.collection_exists(collection):
        if recreate:
            client.delete_collection(collection_name=collection)
        else:
            return
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )


def fetch_existing_ids(client: QdrantClient, collection: str) -> set[str]:
    """Fetch all existing point identifiers from the target collection."""
    existing: set[str] = set()
    if not client.collection_exists(collection):
        return existing
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            with_vectors=False,
            with_payload=False,
            limit=1000,
            offset=offset,
        )
        for point in points:
            existing.add(str(point.id))
        if offset is None:
            break
    return existing


def parse_args() -> argparse.Namespace:
    """CLI definition for source location, batching, and Qdrant connectivity."""
    parser = argparse.ArgumentParser(
        description="Embed question JSON files and push them to Qdrant."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default="local_data",
        help="Root directory containing exam folders (default: %(default)s).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="Number of questions to embed and upsert per batch (default: %(default)s).",
    )
    parser.add_argument(
        "--qdrant-host", default="localhost", help="Qdrant host (default: %(default)s)."
    )
    parser.add_argument(
        "--qdrant-port",
        type=int,
        default=6333,
        help="Qdrant port (default: %(default)s).",
    )
    parser.add_argument(
        "--collection-name",
        default=f"questions_{embedding_config.embeddingSize}",
        help="Target Qdrant collection name (default: %(default)s).",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Drop and recreate the target collection before inserting.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and embed questions without writing to Qdrant.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip records already present in the target Qdrant collection.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes to use for embedding (default: %(default)s).",
    )
    parser.add_argument(
        "--model-id",
        default=DEFAULT_MODEL_ID,
        help="Embedding model identifier to load (default: %(default)s).",
    )
    parser.add_argument(
        "--disable-cuda",
        action="store_true",
        help="Disable CUDA execution provider and run on CPU/CoreML.",
    )
    return parser.parse_args()


def main() -> None:
    """Entry point: build records, embed them in batches, and upsert to Qdrant."""
    args = parse_args()
    global EMBEDDING_MODEL_ID, USE_CUDA
    EMBEDDING_MODEL_ID = args.model_id or DEFAULT_MODEL_ID
    if args.disable_cuda:
        USE_CUDA = False
    root_path = Path(args.root).resolve()
    if not root_path.exists():
        raise SystemExit(f"Root path not found: {root_path}")

    records = build_records(root_path)
    if not records:
        print("No questions found to embed.", file=sys.stderr)
        return

    skipped_existing = 0
    client: QdrantClient | None = None
    if not args.dry_run:
        client = QdrantClient(host=args.qdrant_host, port=args.qdrant_port)
        if args.skip_existing:
            existing_ids = fetch_existing_ids(client, args.collection_name)
            if existing_ids:
                original_count = len(records)
                records = [
                    record
                    for record in records
                    if record.identifier not in existing_ids
                ]
                skipped_existing = original_count - len(records)
    elif args.skip_existing:
        print(
            "Skipping existing records requires a live Qdrant connection; flag ignored in dry-run mode.",
            file=sys.stderr,
        )

    if not records:
        print(
            "No new questions to process after skipping existing entries.",
            file=sys.stderr,
        )
        if client:
            client.close()
        return

    _ensure_embedding_session(EMBEDDING_MODEL_ID)

    vector_size = None
    total_inserted = 0
    processed_records = 0
    total_records = len(records)

    batches = [
        records[i : i + args.batch_size]
        for i in range(0, len(records), args.batch_size)
    ]
    render_progress(0, total_records)

    def handle_embeddings(
        batch: Sequence[QuestionRecord], embeddings: List[List[float]]
    ) -> None:
        nonlocal vector_size, total_inserted, processed_records

        if not embeddings:
            processed_records += len(batch)
            render_progress(processed_records, total_records)
            return

        current_size = len(embeddings[0])
        if vector_size is None:
            vector_size = current_size
            if vector_size != embedding_config.embeddingSize:
                print(
                    f"Warning: embedding_config size {embedding_config.embeddingSize} differs from model output {vector_size}. Using model output size.",
                    file=sys.stderr,
                )
            if client:
                ensure_collection(
                    client,
                    collection=args.collection_name,
                    vector_size=vector_size,
                    recreate=args.recreate,
                )
        elif current_size != vector_size:
            raise RuntimeError(
                f"Inconsistent embedding sizes: expected {vector_size}, got {current_size}"
            )

        if args.dry_run:
            processed_records += len(batch)
            render_progress(processed_records, total_records)
            return

        assert client is not None
        points = [
            PointStruct(id=record.identifier, vector=vector, payload=record.payload)
            for record, vector in zip(batch, embeddings)
        ]
        client.upsert(collection_name=args.collection_name, points=points)
        total_inserted += len(points)
        processed_records += len(batch)
        render_progress(processed_records, total_records)

    try:
        if args.workers > 1:
            with ProcessPoolExecutor(
                max_workers=args.workers,
                initializer=_embedding_initializer,
                initargs=(EMBEDDING_MODEL_ID, USE_CUDA),
            ) as executor:
                futures = [
                    executor.submit(
                        _embed_texts, [record.embedding_text for record in batch]
                    )
                    for batch in batches
                ]
                for batch, future in zip(batches, futures):
                    embeddings = future.result()
                    handle_embeddings(batch, embeddings)
        else:
            for batch in batches:
                embeddings = _embed_texts([record.embedding_text for record in batch])
                handle_embeddings(batch, embeddings)
    finally:
        if client:
            client.close()
        if processed_records < total_records:
            print(file=sys.stderr)

    if not args.dry_run:
        render_progress(processed_records, total_records)
        summary = f"Inserted {total_inserted} questions into collection '{args.collection_name}'."
        if skipped_existing:
            summary += f" Skipped {skipped_existing} existing records."
        print(summary)
    else:
        note = f"Dry run completed. Parsed {len(records)} questions (no data written)."
        if skipped_existing:
            note += f" (Would have skipped {skipped_existing} existing records if connected.)"
        print(note)


if __name__ == "__main__":
    main()
