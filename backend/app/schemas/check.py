from pydantic import BaseModel, Field


class CheckAnswerResponse(BaseModel):
    is_correct: bool = Field(..., description="Whether the answer is correct")
