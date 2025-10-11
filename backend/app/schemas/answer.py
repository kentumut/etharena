from enum import Enum, IntEnum
from uuid import UUID
from pydantic import BaseModel, Field


class AnswerType(str, Enum):
    NUMERIC = "numeric"
    TRUEFALSE = "truefalse"
    OPENENDED = "openended"
    MULTIPLECHOICE = "multiplechoice"


class AnswerCreate(BaseModel):
    value: str = Field(..., description="JSON Answer?")


class AnswerResponse(BaseModel):
    id: UUID  # UUID7?
    value: str = Field(..., description="JSON Answer?")
