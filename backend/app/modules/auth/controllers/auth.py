
from fastapi import APIRouter, status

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
    },
)
async def register(
    user_data: UserRegister,
    service: AuthServiceDep,
):
    return await service.register_user(user_data)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect email or password.",
        },
    },
)
async def login(
    credentials: UserLogin,
    service: AuthServiceDep,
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
