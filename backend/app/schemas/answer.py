from enum import IntEnum
from uuid import UUID
from pydantic import BaseModel, Field


class AnswerType(IntEnum):
    NUMERIC = 1
    TRUEFALSE = 2
    OPENENDED = 3
    MULTIPLECHOICE = 4


class AnswerResponse(BaseModel):
    id: UUID  # UUID7?
    answer: str = Field(..., description="Answer in Markdown format")
