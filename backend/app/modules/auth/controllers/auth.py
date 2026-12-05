from fastapi import APIRouter, status

from app.core.rate_limit_dependencies import (
    LoginRateLimitDep,
    RegisterRateLimitDep,
)
from app.modules.auth.dependencies import (
    AuthServiceDep,
    CurrentUserDep,
)
from app.modules.auth.schemas.users import (
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "An account with this email already exists or the email is reserved.",
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {
            "description": "Registration rate limit exceeded.",
        },
    },
)
async def register(
    user_data: UserRegister,
    service: AuthServiceDep,
    _: RegisterRateLimitDep,
):
    return await service.register_user(user_data)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect email or password.",
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {
            "description": "Login rate limit exceeded.",
        },
    },
)
async def login(
    credentials: UserLogin,
    service: AuthServiceDep,
    _: LoginRateLimitDep,
):
    return await service.login_user(credentials)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Authentication credentials are missing or invalid.",
        },
    },
)
async def get_me(
    current_user: CurrentUserDep,
):
    return current_user
