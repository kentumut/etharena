import os
import json
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import random


@dataclass
class Question:
    id: str
    text: str
    source_file: str
    points: int
    type: str
    embedding_text: str = ""  # Combined text for embedding


def extract_questions_from_json(
    json_data: dict, source_file: str, questions: List[Question], parent_text: str = ""
) -> None:
    """Recursively extract all questions from nested JSON structure"""
    if not json_data:
        return

    for q in json_data.get("questions", []):
        # Get question text
        full_text = q.get("text", "")
        if parent_text and not full_text.startswith(parent_text):
            full_text = f"{parent_text}\n\n{full_text}"

        # Get type and points (handle null values)
        q_type = q.get("type") or "unknown"
        q_points = q.get("points") or 0

        # Create embedding text: combine type and text
        embedding_text = f"[{q_type}] {full_text.strip()}"

        question = Question(
            id=q.get("id", "unknown"),
            text=full_text.strip(),
            source_file=source_file,
            points=q_points,
            type=q_type,
            embedding_text=embedding_text,
        )

        if question.text:  # Only add if there's actual text
            questions.append(question)

        # Recursively process sub-questions
        if "sub_questions" in q and q["sub_questions"]:
            extract_questions_from_json(
                {"questions": q["sub_questions"]},
                source_file,
                questions,
                parent_text=full_text,
            )


def load_all_questions(folders_to_process: List[str]) -> List[Question]:
    """Load all questions from JSON files"""
    questions = []
    root = Path(".")

    for folder_name in folders_to_process:
        questions_dir = root / "output" / folder_name
        if not questions_dir.exists():
            print(f"Warning: {questions_dir} not found, skipping")
            continue

        for question_folder in sorted(questions_dir.glob("question_*")):
            json_path = question_folder / "question.json"

            if json_path.exists():
                try:
                    with open(json_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()

                        # Remove triple backticks if present
                        if content.startswith("```"):
                            # Remove first line with ```json or just ```
                            lines = content.split("\n", 1)
                            if len(lines) > 1:
                                content = lines[1]

                        if content.endswith("```"):
                            # Remove last line with ```
                            content = content.rsplit("\n", 1)[0]

                        data = json.loads(content.strip())
                    extract_questions_from_json(data, str(json_path), questions)
                except Exception as e:
                    print(f"Error loading {json_path}: {e}")

    return questions


def test_embeddings(
    questions: List[Question], model_name: str = "all-MiniLM-L6-v2", n_examples: int = 5
):
    """Test vector embeddings and show random similarity examples"""

    print(f"\n{'=' * 80}")
    print(f"Testing with model: {model_name}")
    print(f"{'=' * 80}\n")

    # Load the embedding model
    print("Loading embedding model...")
    model = SentenceTransformer(model_name)

    # Create embeddings with custom preprocessing for better concept matching
    print(f"Embedding {len(questions)} questions...")

    # Preprocess text to emphasize concepts over specific values
    processed_texts = []
    for q in questions:
        text = q.embedding_text

        # Replace specific numbers with placeholders to focus on concepts
        import re

        text = re.sub(r"\b\d+\.?\d*\b", "[NUM]", text)

        # Replace common variable patterns
        text = re.sub(r"\b[a-z]\s*=\s*[NUM]", "[VAR]=[NUM]", text)

        # Add instruction prefix for BGE models to focus on mathematical concepts
        if "bge" in model_name.lower():
            instruction = "Represent this question for retrieving similar mathematical concepts and problem-solving approaches: "
            text = instruction + text

        processed_texts.append(text)

    embeddings = model.encode(
        processed_texts, show_progress_bar=True, normalize_embeddings=True
    )

    # Calculate similarity matrix
    print("Calculating similarity matrix...")
    similarity_matrix = cosine_similarity(embeddings)

    # Show random examples
    print(f"\n{'=' * 80}")
    print(
        f"Random Similarity Examples (showing top 2 matches with SAME type, >= 0.8 similarity)"
    )
    print(f"{'=' * 80}\n")

    for i in range(n_examples):
        # Pick a random question
        rand_idx = random.randint(0, len(questions) - 1)
        query_question = questions[rand_idx]

        # Get similarity scores for this question
        similarities = similarity_matrix[rand_idx]

        # Filter to only same type questions (excluding the query itself)
        same_type_indices = [
            idx
            for idx in range(len(questions))
            if questions[idx].type == query_question.type and idx != rand_idx
        ]

        if len(same_type_indices) < 2:
            print(
                f"\n--- Example {i + 1} (SKIPPED - not enough questions of type '{query_question.type}') ---\n"
            )
            continue

        # Get similarities for same-type questions only
        same_type_similarities = [(idx, similarities[idx]) for idx in same_type_indices]
        same_type_similarities.sort(key=lambda x: x[1], reverse=True)

        # Filter by 0.8 threshold and get top 2
        top_matches = [(idx, sim) for idx, sim in same_type_similarities if sim >= 0.8][
            :2
        ]

        if len(top_matches) < 2:
            print(
                f"\n--- Example {i + 1} (SKIPPED - not enough matches above 0.8 threshold) ---\n"
            )
            continue

        print(f"\n--- Example {i + 1} ---")
        print(f"\nQUERY Question ({query_question.id}):")
        print(f"Type: {query_question.type} | Points: {query_question.points}")
        print(f"Source: {query_question.source_file}")
        print(f"Text: {query_question.text}")

        for rank, (idx, similarity_score) in enumerate(top_matches, 1):
            match_question = questions[idx]

            print(f"\n  Match #{rank} (similarity: {similarity_score:.4f}):")
            print(
                f"  ID: {match_question.id} | Type: {match_question.type} | Points: {match_question.points}"
            )
            print(f"  Source: {match_question.source_file}")
            print(f"  Text: {match_question.text}")

        print("\n" + "-" * 80)


def main():
    # Automatically detect all folders in ./output/
    output_dir = Path(".") / "output"
    if not output_dir.exists():
        print("No output directory found!")
        return

    # Only include directories (not files) in output/
    folders_to_process = [f.name for f in output_dir.iterdir() if f.is_dir()]

    print(f"Found {len(folders_to_process)} folders in ./output/: {folders_to_process}")

    # Load all questions
    print("Loading questions from JSON files...")
    questions = load_all_questions(folders_to_process)
    print(f"Loaded {len(questions)} questions total\n")

    if not questions:
        print("No questions found! Check your paths.")
        return

    # Test different embedding models - using larger, more powerful models
    models_to_test = [
        "BAAI/bge-large-en-v1.5",  # Large, high quality semantic understanding
    ]

    for model_name in models_to_test:
        test_embeddings(questions, model_name, n_examples=5)


if __name__ == "__main__":
    main()
