from typing import Annotated
from fastapi import APIRouter, Request, Depends
from pydantic import BaseModel, ValidationError


router = APIRouter(prefix="/auth", tags=["auth"])


class User(BaseModel):
    id: str
    name: str


def extract_user(request: Request) -> User | None:
    id = request.headers.get("X-User-Id")
    name = request.headers.get("X-User-Name")
    try:
        return User.model_validate({"id": id, "name": name})
    except ValidationError:
        return None


@router.get("/me", response_model=User|None)
def auth_me(user: Annotated[User|None, Depends(extract_user)]):
    return user
