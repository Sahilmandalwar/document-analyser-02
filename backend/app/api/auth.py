from fastapi import APIRouter, Depends, Response, status

from app.config import get_settings
from app.core.security import create_access_token
from app.dependencies import get_current_user
from app.schemas.auth import (
    AuthResponse,
    AuthUserData,
    LoginRequest,
    LogoutResponse,
    MeResponse,
    RegisterRequest,
    UserPublic,
)
from app.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(payload: RegisterRequest) -> AuthResponse:
    user = register_user(name=payload.name, email=payload.email, password=payload.password)
    return AuthResponse(
        success=True,
        message="Account created successfully",
        data=AuthUserData(user=UserPublic(**user)),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Authenticate user and set HTTP-only JWT cookie",
)
def login(payload: LoginRequest, response: Response) -> AuthResponse:
    settings = get_settings()
    user = authenticate_user(email=payload.email, password=payload.password)
    access_token = create_access_token(subject=user["id"])

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return AuthResponse(
        success=True,
        message="Logged in successfully",
        data=AuthUserData(user=UserPublic(**user)),
    )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Clear authentication cookie",
)
def logout(response: Response) -> LogoutResponse:
    settings = get_settings()
    response.delete_cookie(
        key=settings.COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    return LogoutResponse(success=True, message="Logged out successfully")


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Get current authenticated user profile",
)
def me(current_user: dict[str, str] = Depends(get_current_user)) -> MeResponse:
    return MeResponse(
        success=True,
        data=AuthUserData(user=UserPublic(**current_user)),
    )
