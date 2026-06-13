"""Authentication endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from dbgpt_serve.auth.schemas import LoginRequest, LoginResponse, UserResponse
from dbgpt_serve.auth.service import auth_service
from dbgpt_serve.core import Result
from dbgpt_serve.utils.auth import UserRequest, get_user_from_headers

router = APIRouter()


@router.post("/v1/auth/login", response_model=Result[LoginResponse])
async def login(request: LoginRequest):
    try:
        user = auth_service.authenticate(request.username, request.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    token, expires_at = auth_service.create_token(user)
    return Result.succ(
        LoginResponse(
            token=token,
            expires_at=expires_at,
            user=auth_service.get_user_response(user.user_id),
        )
    )


@router.get("/v1/auth/me", response_model=Result[UserResponse])
async def me(user: UserRequest = Depends(get_user_from_headers)):
    return Result.succ(auth_service.get_user_response(user.user_id or ""))


@router.post("/v1/auth/logout", response_model=Result[bool])
async def logout():
    # Tokens are stateless in the first version. The frontend clears local storage.
    return Result.succ(True)
