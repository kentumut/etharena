#!/usr/bin/env python3
"""
Utility to parse question.json files beneath local_data and print a readable summary.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, List, Optional


def _strip_code_fence(raw: str) -> str:
    """Remove surrounding markdown code fences that wrap JSON content."""
    stripped = raw.strip()
    if not stripped.startswith("```"):
        return stripped

    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    while lines and lines[-1].startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


_INVALID_ESCAPE_RE = re.compile(r"(?<!\\)\\(?![\"\\/bfnrtu])")


def _fix_invalid_escapes(raw: str) -> str:
    """Duplicate stray backslashes so the JSON decoder can process Windows-style paths."""
    return _INVALID_ESCAPE_RE.sub(r"\\\\", raw)


def load_question_payload(path: Path) -> Any:
    """Load and decode the JSON payload from a question.json file."""
    text = path.read_text(encoding="utf-8")
    content = _strip_code_fence(text)
    if not content:
        return None
    stripped = content.lstrip()
    if not stripped or stripped[0] not in "{[":
        return None
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        sanitized = _fix_invalid_escapes(content)
        try:
            return json.loads(sanitized)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Failed to parse JSON in {path}: {exc}") from exc


@dataclass
class Answer:
    """Parsed representation of an answer block."""

    kind: str
    choices: List[str] = field(default_factory=list)
    raw: Any = None

    @classmethod
    def from_json(cls, payload: Any) -> Optional["Answer"]:
        if payload is None:
            return None
        if isinstance(payload, dict):
            choices = payload.get("choices") or []
            return cls(
                kind="choices" if choices else "object",
                choices=list(choices),
                raw=payload,
            )
        return cls(kind=type(payload).__name__, raw=payload)


@dataclass
class Question:
    """Parsed representation of a question node."""

    id: Optional[str]
    points: Optional[float]
    qtype: Optional[str]
    text: Optional[str]
    answer: Optional[Answer]
    sub_questions: List["Question"]

    @classmethod
    def from_json(cls, payload: dict) -> "Question":
        sub_payloads = payload.get("sub_questions") or []
        sub_questions = [cls.from_json(child) for child in sub_payloads]
        return cls(
            id=payload.get("id"),
            points=payload.get("points"),
            qtype=payload.get("type"),
            text=payload.get("text"),
            answer=Answer.from_json(payload.get("answer")),
            sub_questions=sub_questions,
        )

    def iter_all(self) -> Iterable["Question"]:
        yield self
        for child in self.sub_questions:
            yield from child.iter_all()

    def pretty(self, indent: str = "") -> str:
        answer_desc = "none"
        if self.answer:
            if self.answer.kind == "choices" and self.answer.choices:
                answer_desc = f"choices({len(self.answer.choices)})"
            else:
                answer_desc = self.answer.kind
        lines = [
            f"{indent}- id: {self.id or '<?>'}",
            f"{indent}  type: {self.qtype or '<?>'}",
            f"{indent}  points: {self.points if self.points is not None else '<?>'}",
            f"{indent}  answer: {answer_desc}",
        ]
        snippet = (self.text or "").strip().splitlines()
        if snippet:
            preview = snippet[0]
            if len(preview) > 80:
                preview = preview[:77] + "..."
            lines.append(f"{indent}  text: {preview}")
        if self.sub_questions:
            lines.append(f"{indent}  sub_questions:")
            for child in self.sub_questions:
                lines.append(child.pretty(indent + "    "))
        return "\n".join(lines)


def parse_question_file(path: Path) -> List[Question]:
    payload = load_question_payload(path)
    if not payload:
        return []
    questions = payload.get("questions") or []
    if not isinstance(questions, list):
        raise ValueError(f"{path} has unexpected questions payload: {type(questions)}")
    return [Question.from_json(item) for item in questions]


def summarize_questions(questions: Iterable[Question]) -> dict:
    summary = {
        "count": 0,
        "types": {},
        "has_sub_questions": False,
        "answer_kinds": {},
    }
    for question in questions:
        for node in question.iter_all():
            summary["count"] += 1
            tkey = node.qtype or "null"
            summary["types"][tkey] = summary["types"].get(tkey, 0) + 1
            if node.sub_questions:
                summary["has_sub_questions"] = True
            answer_kind = node.answer.kind if node.answer else "none"
            summary["answer_kinds"][answer_kind] = (
                summary["answer_kinds"].get(answer_kind, 0) + 1
            )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse question.json files into structured objects."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default="local_data",
        help="Root directory to search for question.json files (default: %(default)s).",
    )
    parser.add_argument(
        "--show-summary",
        action="store_true",
        help="Print a one-line summary per file instead of the full question tree.",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        raise SystemExit(f"Root path not found: {root}")

    for path in sorted(root.rglob("question.json")):
        questions = parse_question_file(path)
        if args.show_summary:
            summary = summarize_questions(questions)
            types_repr = ", ".join(
                f"{k}:{v}" for k, v in sorted(summary["types"].items())
            )
            answers_repr = ", ".join(
                f"{k}:{v}" for k, v in sorted(summary["answer_kinds"].items())
            )
            print(
                f"{path}: total={summary['count']} types=[{types_repr}] answers=[{answers_repr}] subqs={summary['has_sub_questions']}"
            )
            continue

        print(f"{path}:")
        if not questions:
            print("  (no questions found)")
            continue
        for question in questions:
            print(question.pretty(indent="  "))


if __name__ == "__main__":
    main()
