from typing import Annotated

from fastapi import Depends, Request

from app.core.dependencies import RedisDep
from app.core.rate_limiter import consume_rate_limit


def get_client_ip(request: Request) -> str:
    if request.client is None:
        return "unknown"

    return request.client.host


def create_rate_limit_dependency(
    *,
    key_prefix: str,
    limit: int,
    window_seconds: int,
):
    async def rate_limit(
        request: Request,
        redis: RedisDep,
    ) -> None:
        client_ip = get_client_ip(request)

        key = (
            f"jatri:rate_limit:{key_prefix}:{client_ip}"
        )

        await consume_rate_limit(
            redis=redis,
            key=key,
            limit=limit,
            window_seconds=window_seconds,
        )

    return rate_limit


LoginRateLimitDep = Annotated[
    None,
    Depends(
        create_rate_limit_dependency(
            key_prefix="login",
            limit=5,
            window_seconds=60,
        )
    ),
]

RegisterRateLimitDep = Annotated[
    None,
    Depends(
        create_rate_limit_dependency(
            key_prefix="register",
            limit=3,
            window_seconds=3600,
        )
    ),
]
