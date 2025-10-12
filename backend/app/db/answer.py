from uuid import UUID
from fastapi import HTTPException
from typing import Any, Dict
from datetime import datetime, timedelta, timezone
from ..schemas.answer import AnswerCreate, AnswerResponse
from .pg import get_pool


async def create_answer(
    answer: AnswerCreate, question_id: UUID, user_id: str
) -> Dict[str, Any]:
    try:
        pool = get_pool()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail="Database not initialized")

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO answers (value, question_id, user_id, created_at)
               VALUES ($1, $2, $3, NOW())
               RETURNING id, value, question_id, user_id, created_at""",
            answer.value,
            question_id,
            user_id,
        )
        if row is None:
            raise HTTPException(status_code=500, detail="Failed to create answer")
        return dict(row)


async def get_user_answers(user_id: str) -> list[AnswerResponse]:
    """
    Retrieve all answers submitted by the user.
    """
    try:
        pool = get_pool()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail="Database not initialized")

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT id, value, question_id, user_id, created_at
               FROM answers
               WHERE user_id = $1
               ORDER BY created_at DESC""",
            user_id,
        )

    answers = (
        [
            AnswerResponse(
                id=row["id"],
                value=row["value"],
            )
            for row in rows
        ]
        if rows
        else []
    )
    return answers
