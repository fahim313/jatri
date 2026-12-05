from typing import Annotated

from fastapi import Depends

from app.core.dependencies import RedisDep
from app.core.rate_limiter import consume_rate_limit
from app.db.session import SessionDep
from app.integrations.llm.dependencies import ChatModelDep
from app.modules.auth.dependencies import CurrentUserDep
from app.modules.chat.services.chat import ChatService


def get_chat_service(
    session: SessionDep,
    model: ChatModelDep,
) -> ChatService:
    return ChatService(
        session=session,
        model=model,
    )


ChatServiceDep = Annotated[
    ChatService,
    Depends(get_chat_service),
]
async def enforce_chat_rate_limit(
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> None:
    await consume_rate_limit(
        redis=redis,
        key=f"jatri:rate_limit:chat:{current_user.id}",
        limit=10,
        window_seconds=60,
    )


ChatRateLimitDep = Annotated[
    None,
    Depends(enforce_chat_rate_limit),
]