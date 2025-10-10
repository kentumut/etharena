from typing import Annotated

from fastapi import APIRouter, UploadFile

from .. import ai
from ..schemas import QuestionResponse, AnswerResponse

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(file: UploadFile):
    if file.content_type == "application/pdf":
        content = await file.read()
        return await ai.extract_questions_from_pdf(content)
    elif file.content_type and file.content_type.startswith("image/"):
        content = await file.read()
        await ai.extract_questions_from_image(content)
    else:
        raise ValueError("Unsupported file type")


@router.post("/hints")
async def generate_hints(question: QuestionResponse, answer: AnswerResponse):
    return await ai.generate_hints(question, answer)


@router.post("/check")
async def check_answer(question: QuestionResponse, answer: AnswerResponse):
    return await ai.check_answer(question, answer)


@router.post("/feedback")
async def generate_feedback(question: QuestionResponse, answer: AnswerResponse):
    return await ai.generate_feedback(question, answer)
