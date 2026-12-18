import logging
from datetime import datetime
from time import perf_counter
from zoneinfo import ZoneInfo

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import AgentState, create_agent_graph
from app.core.exceptions.errors import NotFoundError
from app.integrations.llm.dependencies import get_router_model
from app.modules.chat.repositories.chat import ChatRepository
from app.modules.chat.schemas.chat import (
    ChatReferences,
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationItem,
    ConversationMessagesResponse,
    MessageItem,
)
from app.modules.chat.services.prompts import JATRI_SYSTEM_PROMPT
from app.modules.chat.services.question_router import QuestionRouter
from app.modules.chat.services.references import build_references
from app.modules.chat.services.titles import make_title

logger = logging.getLogger("uvicorn.error")


class ChatService:
    def __init__(
        self,
        session: AsyncSession,
        model: BaseChatModel,
    ) -> None:
        self.session = session
        self.repository = ChatRepository(session)
        self.model = model
        self.question_router = QuestionRouter(get_router_model())

    @staticmethod
    def _build_conversation_context(history) -> str:
        context_parts: list[str] = []

        for message in history:
            role = "User" if message.role == "user" else "Assistant"
            context_parts.append(f"{role}: {message.content}")

        return "\n".join(context_parts)

    @staticmethod
    def _extract_text(content: str | list) -> str:
        if isinstance(content, str):
            return content

        parts: list[str] = []

        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)

        return "\n".join(parts)

    @staticmethod
    def _safe_references(
        messages: list[AnyMessage],
        reply: str,
    ) -> ChatReferences:
        try:
            return build_references(messages, reply)
        except Exception:
            logger.exception("Failed to build chat references")
            return ChatReferences()

    async def send_message(
        self,
        user_id: int,
        request: ChatRequest,
    ) -> ChatResponse:
        request_started = perf_counter()
        conversation_id = None

        try:
            db_started = perf_counter()

            if request.conversation_id is None:
                conversation = await self.repository.create_conversation(
                    user_id=user_id,
                    title=make_title(request.content),
                )
            else:
                conversation = await self.repository.get_conversation(
                    conversation_id=request.conversation_id,
                    user_id=user_id,
                )

                if conversation is None:
                    raise NotFoundError(
                        "Conversation",
                        str(request.conversation_id),
                    )

            conversation_id = conversation.id

            logger.info(
                "Conversation setup completed in %.3fs | Conversation ID: %s",
                perf_counter() - db_started,
                conversation_id,
            )

            db_started = perf_counter()

            history = await self.repository.get_messages(
                conversation_id=conversation.id,
                limit=6,
            )

            logger.info(
                "History retrieval completed in %.3fs | Conversation ID: %s",
                perf_counter() - db_started,
                conversation_id,
            )

            conversation_context = self._build_conversation_context(
                history
            )

            router_started = perf_counter()

            route = await self.question_router.route(
                question=request.content,
                conversation_context=conversation_context,
            )

            logger.info(
                "Router completed in %.3fs | Conversation ID: %s | Types: %s",
                perf_counter() - router_started,
                conversation_id,
                [item.value for item in route.question_types],
            )

            messages: list[AnyMessage] = []

            for message in history:
                if message.role == "user":
                    messages.append(
                        HumanMessage(content=message.content)
                    )
                else:
                    messages.append(
                        AIMessage(content=message.content)
                    )

            messages.append(
                HumanMessage(content=request.content)
            )

            current_date = datetime.now(
                ZoneInfo("Asia/Dhaka")
            ).date().isoformat()

            system_prompt = JATRI_SYSTEM_PROMPT.replace(
                "{current_date}",
                current_date,
            )

            graph = create_agent_graph(
                session=self.session,
                model=self.model,
                system_prompt=system_prompt,
                question_types=route.question_types,
                response_language=route.response_language,
            )

            logger.info(
                "Starting agent execution | Conversation ID: %s",
                conversation_id,
            )

            initial_state: AgentState = {
                "messages": messages,
            }

            agent_started = perf_counter()

            result = await graph.ainvoke(initial_state)

            logger.info(
                "Agent graph completed in %.3fs | Conversation ID: %s",
                perf_counter() - agent_started,
                conversation_id,
            )

            final_message = result["messages"][-1]
            reply = self._extract_text(final_message.content)

            reference_started = perf_counter()

            references = self._safe_references(
                result["messages"],
                reply,
            )

            logger.info(
                "Reference building completed in %.3fs | Conversation ID: %s",
                perf_counter() - reference_started,
                conversation_id,
            )

            db_started = perf_counter()

            await self.repository.create_message(
                conversation_id=conversation.id,
                role="user",
                content=request.content,
            )

            await self.repository.create_message(
                conversation_id=conversation.id,
                role="assistant",
                content=reply,
                extras=(
                    None
                    if references.is_empty()
                    else references.model_dump(mode="json")
                ),
            )

            await self.session.commit()

            logger.info(
                "Message persistence and commit completed in %.3fs | Conversation ID: %s",
                perf_counter() - db_started,
                conversation_id,
            )

            logger.info(
                "Total chat request completed in %.3fs | Conversation ID: %s",
                perf_counter() - request_started,
                conversation_id,
            )

            return ChatResponse(
                conversation_id=conversation.id,
                reply=reply,
                sources=references.sources,
                jobs=references.jobs,
                agencies=references.agencies,
            )

        except Exception:
            await self.session.rollback()

            logger.exception(
                "Chat request failed | User ID: %s | Conversation ID: %s | Elapsed: %.3fs",
                user_id,
                conversation_id,
                perf_counter() - request_started,
            )

            raise

    async def get_conversations(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
    ) -> ConversationHistoryResponse:
        conversations = await self.repository.get_conversations(
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

        total = await self.repository.count_conversations(
            user_id=user_id,
        )

        return ConversationHistoryResponse(
            items=[
                ConversationItem.model_validate(conversation)
                for conversation in conversations
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def get_conversation_messages(
        self,
        conversation_id: int,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> ConversationMessagesResponse:
        conversation = await self.repository.get_conversation(
            conversation_id=conversation_id,
            user_id=user_id,
        )

        if conversation is None:
            raise NotFoundError(
                "Conversation",
                str(conversation_id),
            )

        messages = await self.repository.get_conversation_messages(
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
        )

        total = await self.repository.count_messages(
            conversation_id=conversation.id,
        )

        return ConversationMessagesResponse(
            conversation_id=conversation.id,
            items=[
                MessageItem.model_validate(message)
                for message in messages
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def delete_conversation(
        self,
        conversation_id: int,
        user_id: int,
    ) -> None:
        try:
            conversation = await self.repository.get_conversation(
                conversation_id=conversation_id,
                user_id=user_id,
            )

            if conversation is None:
                raise NotFoundError(
                    "Conversation",
                    str(conversation_id),
                )

            await self.repository.delete_conversation(conversation)
            await self.session.commit()

        except Exception:
            await self.session.rollback()
            raise
