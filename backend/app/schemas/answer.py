from uuid import UUID
from pydantic import BaseModel, Field


class AnswerResponse(BaseModel):
    id: UUID  # UUID7?
