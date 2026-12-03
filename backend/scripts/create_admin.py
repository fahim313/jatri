import asyncio
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.auth.models.users import User
from app.modules.auth.repositories.users import UserRepository


async def create_admin():
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password: ")
    confirm_password = getpass("Confirm password: ")

    seed_admin_email = (settings.SEED_ADMIN_EMAIL or "").strip().lower()

    if not seed_admin_email:
        print("SEED_ADMIN_EMAIL is not configured.")
        return

    if not name or not email or not password:
        print("All fields are required.")
        return

    if email != seed_admin_email:
        print("Email does not match SEED_ADMIN_EMAIL.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    async with SessionLocal() as session:
        repository = UserRepository(session)

        existing_admin = await session.scalar(
            select(User).where(User.role == "admin")
        )

        if existing_admin:
            print("An admin account already exists.")
            return

        existing_user = await repository.get_by_email(email)

        if existing_user:
            print("An account with this email already exists.")
            return

        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )

        try:
            session.add(admin)
            await session.commit()
            print(f"Admin account created successfully: {admin.email}")

        except IntegrityError:
            await session.rollback()
            print("Admin account could not be created due to a database conflict.")


if __name__ == "__main__":
    asyncio.run(create_admin())
