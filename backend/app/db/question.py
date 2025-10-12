from fastapi import HTTPException
from typing import Any, Dict, List
from uuid import UUID
from ..schemas.question import QuestionResponse
from ..embedding import embed_strings
from . import qdrant
from .pg import get_pool


async def create_question(question: QuestionResponse, user_id: str) -> Dict[str, Any]:
    try:
        # Generate embedding for the question
        embeddings = embed_strings([question.question])

        # Insert into Qdrant
        qdrant.put_questions([question], embeddings)

        # Return the question data as a dict
        return question.model_dump()
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to create question: {str(e)}"
        )


async def flag_and_delete_question(question_id: UUID) -> Dict[str, str]:
    """
    Flag and delete a question, but only if it was AI-generated.

    Args:
        question_id: The UUID of the question to flag and delete

    Returns:
        A dict with a success message

    Raises:
        HTTPException: If question not found, not AI-generated, or deletion fails
    """
    try:
        # Get the question to check if it's AI-generated
        questions = qdrant.get_questions_by_id([str(question_id)])

        if not questions:
            raise HTTPException(status_code=404, detail="Question not found")

        question = questions[0]

        # Check if the question is AI-generated
        if not question.aiGen:
            raise HTTPException(
                status_code=403, detail="Cannot delete question: not AI-generated"
            )

        # Delete the question
        qdrant.delete_question_by_id([str(question_id)])

        return {"message": f"Question {question_id} flagged and deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to flag/delete question: {str(e)}"
        )


async def get_user_questions(user_id: str) -> List[str]:
    """
    Retrieve all question IDs that the user has answered.
    """
    try:
        pool = get_pool()
    except RuntimeError:
        raise HTTPException(status_code=500, detail="Database not initialized")

    async with pool.acquire() as conn:
        # Get all unique question_ids that the user has answered
        rows = await conn.fetch(
            """
            SELECT DISTINCT question_id
            FROM answers
            WHERE user_id = $1
            """,
            user_id,
        )
        question_ids = [str(row["question_id"]) for row in rows]

    return question_ids
