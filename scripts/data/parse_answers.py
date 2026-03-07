#!/usr/bin/env python3
"""
Parse paired question.json/answer.json files and emit merged payloads that
include the validated answer alongside the original question metadata.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.data.parse_questions import load_question_payload


@dataclass
class MergedQuestion:
    question_path: Path
    answer_path: Path
    payload: dict[str, Any]

    def to_json(self, *, pretty: bool = False) -> str:
        data = {
            "question_path": str(self.question_path),
            "answer_path": str(self.answer_path),
            "payload": self.payload,
        }
        if pretty:
            return json.dumps(data, indent=2, ensure_ascii=False)
        return json.dumps(data, ensure_ascii=False)


def load_answer_payload(path: Path) -> dict[str, Any] | None:
    """Load the raw answer.json payload."""
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse JSON in {path}: {exc}") from exc


def merge_question_answer(
    question_payload: dict[str, Any], answer_payload: dict[str, Any]
) -> dict[str, Any]:
    """Attach the validated answer block to each question node."""
    merged = deepcopy(question_payload)
    questions = merged.get("questions")
    if not isinstance(questions, list):
        return merged
    validated_answer = answer_payload.get("answer")
    for item in questions:
        if isinstance(item, dict):
            item["validated_answer"] = validated_answer
    return merged


def iter_merged_questions(root: Path) -> Iterable[MergedQuestion]:
    for answer_path in sorted(root.rglob("answer.json")):
        question_path = answer_path.with_name("question.json")
        if not question_path.exists():
            continue
        question_payload = load_question_payload(question_path)
        if not question_payload:
            continue
        answer_payload = load_answer_payload(answer_path)
        if answer_payload is None:
            continue
        merged_payload = merge_question_answer(question_payload, answer_payload)
        yield MergedQuestion(
            question_path=question_path, answer_path=answer_path, payload=merged_payload
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Combine question.json files with their validated answers from answer.json."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default="local_data",
        help="Root directory that contains exam folders (default: %(default)s).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional file to write JSON Lines output. Defaults to stdout.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print each merged entry (more readable, but not JSON Lines compatible).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.root).resolve()
    if not root.exists():
        raise SystemExit(f"Root path not found: {root}")

    merged_entries = list(iter_merged_questions(root))
    if not merged_entries:
        print("No question/answer pairs found.")
        return

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as fh:
            for entry in merged_entries:
                fh.write(entry.to_json(pretty=args.pretty))
                fh.write("\n")
        print(f"Wrote {len(merged_entries)} merged entries to {args.output}")
        return

    for entry in merged_entries:
        try:
            print(entry.to_json(pretty=args.pretty))
        except BrokenPipeError:
            sys.stdout = open(os.devnull, "w")
            sys.exit(0)


if __name__ == "__main__":
    main()
if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
