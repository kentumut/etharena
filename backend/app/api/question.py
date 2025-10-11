from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..ai import search_questions_by_text
from ..schemas import QuestionResponse

router = APIRouter(prefix="/question", tags=["questions"])


class SearchRequest(BaseModel):
    query: str = Field(description="The search query string")
    top_k: int = Field(5, description="Number of top similar questions to retrieve")


@router.post("/search", response_model=list[QuestionResponse])
async def search_questions(data: SearchRequest) -> list[QuestionResponse]:
    return await search_questions_by_text(data.query, data.top_k)
