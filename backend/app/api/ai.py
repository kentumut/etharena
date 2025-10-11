from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel, Field
from .. import ai
from ..schemas import AnswerResponse, QuestionResponse, AnswerCreate, HintResponse
from ..schemas.answer import AnswerType

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(file: UploadFile) -> list[QuestionResponse]:
    if file.content_type not in ["application/pdf", "image/png", "image/jpeg"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    questions = await ai.extract_question_from_file(
        content, mime_type="application/pdf"
    )

    # If ai.extract_questions_from_file returns a list of QuestionResponse, return it directly
    if questions:
        return questions

    # Fallback example if no questions are extracted
    return [
        QuestionResponse(
            id=UUID("018f8e82-9d6c-7c3a-b4a4-187d5d25c115"),
            question="Which of the following is the middle value of the dataset $[1, 2, 3, 4, 5]$?",
            aiGen=True,
            answerType=AnswerType.MULTIPLECHOICE,
            answer=AnswerResponse(
                id=UUID("018f8e82-9d6c-7c3a-b4a4-187d5d25c116"),
                value="3",
            ),
            answerOptions=["1", "2", "3", "4", "5"],
        )
    ]


@router.post("/hints", response_model=HintResponse)
async def generate_hints(questionId: UUID, previousHints: list[str] = []):
    try:
        return await ai.generate_hint(str(questionId), previousHints)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e


class CheckRequest(BaseModel):
    questionId: UUID
    userAnswer: AnswerCreate = Field(description="The answer provided by the user")


@router.post("/check", response_model=bool)
async def check_answer(request: CheckRequest):
    try:
        return await ai.check_answer(str(request.questionId), request.userAnswer)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e


FeedbackRequest = CheckRequest


@router.post("/feedback", response_model=dict[str, Any])
async def generate_feedback(request: FeedbackRequest):
    try:
        return await ai.generate_feedback(str(request.questionId), request.userAnswer)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e
