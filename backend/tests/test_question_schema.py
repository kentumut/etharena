from __future__ import annotations

from app.schemas import AnswerType, QuestionResponse


def test_from_qdrant_payload_maps_question_and_answer() -> None:
    payload = {
        "question_type": "multiple_choice",
        "validated_answer": {"text": "3"},
        "final_answer_text": "3",
        "question_json": {
            "id": "not-a-uuid",
            "text": "Which value is in the middle?",
        },
    }

    question = QuestionResponse.from_qdrant_payload(payload)

    assert question.question == "Which value is in the middle?"
    assert question.answerType == AnswerType.MULTIPLECHOICE
    assert question.answer is not None
    assert question.answer.value == "3"
