from typing import Annotated
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, ValidationError

from ..config import app_settings

router = APIRouter(prefix="/auth", tags=["auth"])


class User(BaseModel):
    id: str
    name: str


async def extract_user(request: Request) -> User | None:
    id = request.headers.get("X-User-Id")
    name = request.headers.get("X-User-Name")
    try:
        return User.model_validate({"id": id, "name": name})
    except ValidationError:
        return None


async def extract_user_id(request: Request) -> str | None:
    user_id = request.headers.get("X-User-Id")
    if user_id is None:
        if not app_settings.production:
            return "dev-user"
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user_id


UserDep = Annotated[User | None, Depends(extract_user)]
UserIdDep = Annotated[str, Depends(extract_user_id)]


@router.get("/me", response_model=User | None)
def auth_me(user: UserDep):
    return user
