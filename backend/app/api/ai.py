from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel, Field
from .auth import UserIdDep
from ..db import question, answer
from .. import ai
from ..schemas import AnswerResponse, QuestionResponse, AnswerCreate, FeedbackResponse
from ..schemas.answer import AnswerType

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(
    file: UploadFile,
    user_id: UserIdDep,
) -> list[QuestionResponse]:
    if file.content_type not in ["application/pdf", "image/png", "image/jpeg"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    questions = await ai.extract_question_from_file(
        content, mime_type=file.content_type
    )

    pastUserQuestions = await question.get_user_questions(user_id=user_id)

    generatedQuestions = await ai.get_or_generate_similar_questions(
        questions, exclude_ids=set(pastUserQuestions)
    )
    try:
        _ = await question.create_question(
            question=generatedQuestions[0], user_id=user_id
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to create question: {str(e)}"
        )

    # If ai.extract_questions_from_file returns a list of QuestionResponse, return it directly
    if generatedQuestions:
        return generatedQuestions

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


@router.post("/hints", response_model=str)
async def generate_hints(questionId: UUID, previousHints: list[str] = []):
    try:
        return await ai.generate_hint(str(questionId), previousHints)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e


class CheckRequest(BaseModel):
    questionId: UUID
    userAnswer: AnswerCreate = Field(description="The answer provided by the user")


@router.post("/submit", status_code=201)
async def submit_answer(user_id: UserIdDep, request: CheckRequest):
    """
    Submit an answer without checking correctness.
    Used for fast evaluation where answers are compared later.
    """
    try:
        result = await answer.create_answer(
            request.userAnswer, request.questionId, user_id
        )
        return {"message": "Answer submitted successfully", "answer_id": result["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to create answer") from e


@router.post("/check", response_model=bool)
async def check_answer(user_id: UserIdDep, request: CheckRequest):
    try:
        _ = await answer.create_answer(request.userAnswer, request.questionId, user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to create answer") from e
    try:
        return await ai.check_answer(str(request.questionId), request.userAnswer)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e


FeedbackRequest = CheckRequest


@router.post("/feedback", response_model=FeedbackResponse)
async def generate_feedback(request: FeedbackRequest):
    try:
        return await ai.generate_feedback(str(request.questionId), request.userAnswer)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Question not found") from e
