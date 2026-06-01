from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token
from app.schemas.user import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserPublic,
    UserRegister,
)
from app.services import user_service

router = APIRouter()

_FORGOT_MESSAGE = "若该账号已注册，请按提示完成密码重置。"


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: UserRegister) -> TokenResponse:
    user = user_service.register_user(payload)
    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin) -> TokenResponse:
    user = user_service.authenticate_user(payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user.role.value != "customer":
        raise HTTPException(status_code=403, detail="请使用商家后台入口登录商家账号")
    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserPublic)
def read_me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current_user


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(payload: ForgotPasswordRequest) -> ForgotPasswordResponse:
    reset_token = user_service.create_password_reset_token_for_username(
        payload.username
    )
    response = ForgotPasswordResponse(message=_FORGOT_MESSAGE)
    if reset_token and settings.password_reset_expose_token:
        response.reset_token = reset_token
    return response


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest) -> MessageResponse:
    user_service.reset_password_with_token(
        payload.username,
        payload.token,
        payload.new_password,
    )
    return MessageResponse(message="密码已重置，请使用新密码登录")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> MessageResponse:
    user_service.change_password(
        current_user.id,
        payload.current_password,
        payload.new_password,
    )
    return MessageResponse(message="密码已修改")
