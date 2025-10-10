from uuid import UUID
from pydantic import BaseModel, Field


class CourseResponse(BaseModel):
    id: UUID  # UUID; lets to uuid7
