from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions.handlers import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = Redis.from_url(
        settings.REDIS_URL.get_secret_value(),
        decode_responses=True,
    )

    try:
        await redis_client.ping()
        app.state.redis = redis_client

        yield

    finally:
        await redis_client.aclose()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_ENV == "development",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After"],
)

register_exception_handlers(app)

app.include_router(api_router)
