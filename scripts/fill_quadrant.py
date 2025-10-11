#!/usr/bin/env python3
"""
End-to-end utility that
1. walks a local exam export and parses every `question.json`,
2. flattens questions plus their sub-questions into standalone records,
3. embeds each record using the backend embedding model, and
4. writes both embeddings and source metadata into a Qdrant collection.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator, List, Sequence
from uuid import uuid4

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams
except ImportError as exc:  # pragma: no cover - optional dependency
    raise SystemExit("Missing dependency 'qdrant-client'. Install it with 'pip install qdrant-client'.") from exc

from backend.app.config import embedding_config
from backend.app.embedding import embed_strings, model_id
from scripts.parse_questions import Question, parse_question_file


@dataclass
class QuestionRecord:
    """Transient representation of a Qdrant point."""

    identifier: str
    # JSON text used for embedding so the vector reflects the full question structure.
    embedding_text: str
    # Metadata payload persisted alongside the vector.
    payload: dict


def chunked(items: Sequence[QuestionRecord], size: int) -> Iterator[Sequence[QuestionRecord]]:
    """Yield fixed-size slices from the given sequence."""
    for start in range(0, len(items), size):
        yield items[start : start + size]


def render_progress(processed: int, total: int, *, width: int = 40) -> None:
    """Render a simple textual progress bar."""
    if total <= 0:
        return
    fraction = min(max(processed / total, 0.0), 1.0)
    filled = int(round(width * fraction))
    bar = "#" * filled + "-" * (width - filled)
    end = "\n" if processed >= total else ""
    print(f"\rProgress [{bar}] {processed}/{total}", end=end, file=sys.stderr, flush=True)


def iter_question_nodes(question: Question) -> Iterator[Question]:
    """Depth-first traversal over a question and all its sub-questions."""
    yield question
    for child in question.sub_questions:
        yield from iter_question_nodes(child)


def build_records(root: Path) -> List[QuestionRecord]:
    """Parse every question file under `root` and return the flattened question records."""
    records: list[QuestionRecord] = []
    for file_path in sorted(root.rglob("question.json")):
        questions = parse_question_file(file_path)
        if not questions:
            continue
        relative_path = file_path.relative_to(root)
        for question in questions:
            for node in iter_question_nodes(question):
                data = asdict(node)
                embedding_text = json.dumps(data, ensure_ascii=False, sort_keys=True)
                if not embedding_text.strip():
                    continue
                # Payload mirrors what we want to inspect from Qdrant later.
                payload = {
                    "source_file": str(relative_path),
                    "question_id": node.id,
                    "question_type": node.qtype,
                    "points": node.points,
                    "question_json": data,
                    "embedding_model": model_id,
                }
                records.append(
                    QuestionRecord(
                        identifier=str(uuid4()),
                        embedding_text=embedding_text,
                        payload=payload,
                    )
                )
    return records


def ensure_collection(client: QdrantClient, *, collection: str, vector_size: int, recreate: bool) -> None:
    """Create (optionally recreating) the target Qdrant collection with the right vector size."""
    if client.collection_exists(collection):
        if recreate:
            client.delete_collection(collection_name=collection)
        else:
            return
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )


def parse_args() -> argparse.Namespace:
    """CLI definition for source location, batching, and Qdrant connectivity."""
    parser = argparse.ArgumentParser(description="Embed question JSON files and push them to Qdrant.")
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
        "--qdrant-host",
        default="localhost",
        help="Qdrant host (default: %(default)s).",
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
    return parser.parse_args()


def main() -> None:
    """Entry point: build records, embed them in batches, and upsert to Qdrant."""
    args = parse_args()
    root_path = Path(args.root).resolve()
    if not root_path.exists():
        raise SystemExit(f"Root path not found: {root_path}")

    records = build_records(root_path)
    if not records:
        print("No questions found to embed.", file=sys.stderr)
        return

    vector_size = None
    total_inserted = 0
    processed_records = 0
    total_records = len(records)
    client: QdrantClient | None = None
    if not args.dry_run:
        client = QdrantClient(host=args.qdrant_host, port=args.qdrant_port)

    render_progress(0, total_records)
    try:
        for batch in chunked(records, args.batch_size):
            embeddings = embed_strings([record.embedding_text for record in batch])
            if not embeddings:
                processed_records += len(batch)
                render_progress(processed_records, total_records)
                continue
            current_size = len(embeddings[0])
            if vector_size is None:
                vector_size = current_size
                if vector_size != embedding_config.embeddingSize:
                    print(
                        f"Warning: embedding_config size {embedding_config.embeddingSize} "
                        f"differs from model output {vector_size}. Using model output size.",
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
                raise RuntimeError(f"Inconsistent embedding sizes: expected {vector_size}, got {current_size}")

            if args.dry_run:
                processed_records += len(batch)
                render_progress(processed_records, total_records)
                continue

            assert client is not None
            points = [
                PointStruct(id=record.identifier, vector=vector, payload=record.payload)
                for record, vector in zip(batch, embeddings, strict=True)
            ]
            client.upsert(collection_name=args.collection_name, points=points)
            total_inserted += len(points)
            processed_records += len(batch)
            render_progress(processed_records, total_records)
    finally:
        if client:
            client.close()
        # ensure trailing newline if progress did not complete
        if processed_records < total_records:
            print(file=sys.stderr)

    if not args.dry_run:
        render_progress(processed_records, total_records)
        print(f"Inserted {total_inserted} questions into collection '{args.collection_name}'.")
    else:
        print(f"Dry run completed. Parsed {len(records)} questions (no data written).")


if __name__ == "__main__":
    main()
