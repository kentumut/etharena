from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .. import ai
from ..schemas import AnswerResponse, QuestionResponse
from ..schemas.answer import AnswerType

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(file: UploadFile) -> list[QuestionResponse]:
    import uuid

    if file.content_type not in ["application/pdf", "image/png", "image/jpeg"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    questions = await ai.extract_questions_from_file(
        content, mime_type=file.content_type
    )

    # If ai.extract_questions_from_file returns a list of QuestionResponse, return it directly
    if questions:
        return questions

    # Fallback example if no questions are extracted
    return [
        QuestionResponse(
            id=uuid.UUID("018f8e82-9d6c-7c3a-b4a4-187d5d25c115"),
            question="Which of the following is the middle value of the dataset $[1, 2, 3, 4, 5]$?",
            aiGen=True,
            answerType=AnswerType.MULTIPLECHOICE,
            answer=AnswerResponse(
                id=uuid.UUID("018f8e82-9d6c-7c3a-b4a4-187d5d25c116"),
                answer="3",
            ),
            answerOptions=["1", "2", "3", "4", "5"],
        )
    ]


@router.post("/hints")
async def generate_hints(question: QuestionResponse, previousHints: list[str] = []):
    return await ai.generate_hint(question, previousHints)


class CheckRequest(BaseModel):
    question: QuestionResponse = Field(
        description="The question to check the answer for. May include reference answer."
    )
    userAnswer: AnswerResponse = Field(description="The answer provided by the user")


@router.post("/check")
async def check_answer(request: CheckRequest):
    return await ai.check_answer(request.question, request.userAnswer)


FeedbackRequest = CheckRequest


@router.post("/feedback")
async def generate_feedback(request: FeedbackRequest):
    return await ai.generate_feedback(request.question, request.userAnswer)
