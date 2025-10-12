from pydantic import BaseModel, Field


class FeedbackResponse(BaseModel):
    """Schema for feedback generation response"""

    comparison_result: str = Field(
        ...,
        description="Result of comparing user's answer with correct answer",
        min_length=1,
        alias="comparisonResult",
    )
    justification: str = Field(
        ...,
        description="Detailed justification explaining the comparison",
        min_length=1,
    )
    consistent_statements: str = Field(
        ...,
        description="Statements that are consistent between answers",
        min_length=1,
        alias="consistentStatements",
    )
    inconsistent_statements: str = Field(
        ...,
        description="Statements that are inconsistent between answers",
        min_length=1,
        alias="inconsistentStatements",
    )
