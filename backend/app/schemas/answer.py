from uuid import UUID
from pydantic import BaseModel, Field


class QuestionResponse(BaseModel):
    id: UUID  # UUID7?
