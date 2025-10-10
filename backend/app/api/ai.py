from fastapi import APIRouter, UploadFile, HTTPException

from .. import ai
from ..schemas import QuestionResponse, AnswerResponse

router = APIRouter(prefix="/question", tags=["question"])


@router.post("/generate", response_model=list[QuestionResponse])
async def generate_question(file: UploadFile) -> list[QuestionResponse]:
    if file.content_type == "application/pdf":
        content = await file.read()
        questions = await ai.extract_questions_from_pdf(content)
    elif file.content_type and file.content_type.startswith("image/"):
        content = await file.read()
        questions = await ai.extract_questions_from_image(content)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    return await ai.get_or_generate_similar_questions(questions)


@router.post("/hints")
async def generate_hints(question: QuestionResponse, answer: AnswerResponse):
    return await ai.generate_hints(question, answer)


@router.post("/check")
async def check_answer(question: QuestionResponse, answer: AnswerResponse):
    return await ai.check_answer(question, answer)


@router.post("/feedback")
async def generate_feedback(question: QuestionResponse, answer: AnswerResponse):
    return await ai.generate_feedback(question, answer)
