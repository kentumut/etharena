from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .. import ai
from ..schemas import AnswerResponse, QuestionResponse

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(file: UploadFile) -> list[QuestionResponse]:
    if file.content_type not in ["application/pdf", "image/png", "image/jpeg"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    questions = await ai.extract_questions_from_file(
        content, mime_type="application/pdf"
    )

    return await ai.get_or_generate_similar_questions(questions)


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
