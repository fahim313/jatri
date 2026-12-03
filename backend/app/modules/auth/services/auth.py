from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.exceptions.errors import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.modules.auth.repositories.users import UserRepository
from app.modules.auth.schemas.users import (
    TokenResponse,
    UserLogin,
    UserRegister,
)


class AuthService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def register_user(self, user_data: UserRegister):
        email = user_data.email.strip().lower()
        admin_email = (settings.SEED_ADMIN_EMAIL or "").strip().lower()

        if admin_email and email == admin_email:
            raise ConflictError("User", email)

        existing_user = await self.repository.get_by_email(email)

        if existing_user:
            raise ConflictError("User", email)

        try:
            user = await self.repository.create(
                {
                    "name": user_data.name,
                    "email": email,
                    "password_hash": hash_password(user_data.password),
                    "role": "user",
                }
            )

            await self.repository.session.commit()

        except IntegrityError:
            await self.repository.session.rollback()

            existing_user = await self.repository.get_by_email(email)

            if existing_user:
                raise ConflictError("User", email) from None

            raise

        return user

    async def login_user(self, credentials: UserLogin) -> TokenResponse:
        email = credentials.email.strip().lower()
        user = await self.repository.get_by_email(email)

        if not user or not verify_password(
            credentials.password,
            user.password_hash,
        ):
            raise UnauthorizedError("Incorrect email or password")

        access_token = create_access_token(user.id)

        return TokenResponse(access_token=access_token)
