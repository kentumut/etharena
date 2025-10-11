from fastapi import APIRouter
from pydantic import BaseModel, Field
from uuid import UUID

from ..ai import search_questions_by_text
from ..schemas import QuestionResponse
from ..db import question

router = APIRouter(prefix="/question", tags=["questions"])


class SearchRequest(BaseModel):
    query: str = Field(description="The search query string")
    top_k: int = Field(5, description="Number of top similar questions to retrieve")


@router.post("/search", response_model=list[QuestionResponse])
async def search_questions(data: SearchRequest) -> list[QuestionResponse]:
    return await search_questions_by_text(data.query, data.top_k)


@router.delete("/flag/{question_id}", response_model=dict[str, str])
async def flag_question(question_id: UUID):
    """
    Flag and delete a question. Only AI-generated questions can be deleted.

    Args:
        question_id: UUID of the question to flag and delete

    Returns:
        Success message if the question was deleted

    Raises:
        404: Question not found
        403: Question is not AI-generated (cannot be deleted)
        500: Server error during deletion
    """
    return await question.flag_and_delete_question(question_id)
