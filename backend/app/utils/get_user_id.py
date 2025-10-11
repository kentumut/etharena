from fastapi import Header, HTTPException, status
from typing import Optional


def get_user_id(x_user_id: Optional[str] = Header(None, alias="X-user-id")) -> str:
    """
    Extract user ID from X-user-id header.

    Args:
        x_user_id: User ID from the X-user-id header

    Returns:
        str: The user ID

    Raises:
        HTTPException: If X-user-id header is missing or empty

    Usage:
        from fastapi import Depends
        from app.utils import get_user_id

        @router.get("/endpoint")
        def my_endpoint(user_id: str = Depends(get_user_id)):
            # user_id will contain the value from X-User-Id header
            return {"user_id": user_id}
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-User-Id header is required",
        )

    return x_user_id
