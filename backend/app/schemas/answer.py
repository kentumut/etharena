from enum import IntEnum
from uuid import UUID
from pydantic import BaseModel, Field


class AnswerType(IntEnum):
    NUMERIC = 1
    TRUEFALSE = 2
    OPENENDED = 3


class AnswerResponse(BaseModel):
    id: UUID  # UUID7?
