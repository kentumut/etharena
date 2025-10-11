from pydantic import BaseModel, Field


class HintResponse(BaseModel):
    hint: str = Field(..., description="The hint text for the question")
