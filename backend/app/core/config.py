from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Jatri"
    APP_ENV: Literal["development", "staging", "production"] = "production"
    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "https://jatri-psi.vercel.app",
    ]

    DB_HOST: str = "localhost"
    DB_PORT: int = 5433
    DB_USER: str = "postgres"
    DB_PASSWORD: SecretStr
    DB_NAME: str = "jatri"

    REDIS_URL: SecretStr

    SEED_ADMIN_EMAIL: str
    SECRET_KEY: SecretStr
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    JWT_ISSUER: str = "jatri-api"
    JWT_AUDIENCE: str = "jatri-client"

    GROQ_API_KEY: SecretStr
    GROQ_ROUTER_MODEL: str
    GROQ_MODEL: str

    JINA_API_KEY: SecretStr = SecretStr("")
    EMBEDDING_MODEL: str = "jina-embeddings-v3"
    EMBEDDING_DIMENSION: int = 768

    @property
    def DATABASE_URL(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        )

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]


settings = get_settings()
