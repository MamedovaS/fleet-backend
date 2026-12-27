from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, get_auth_service
from app.schemas.user import LoginRequest, TokenOut, UserOut
from app.services.user_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, auth: Annotated[AuthService, Depends(get_auth_service)]):
    token, user = auth.login(body.username, body.password)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
