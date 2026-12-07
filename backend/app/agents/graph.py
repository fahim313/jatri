import json
import logging
from time import perf_counter
from uuid import uuid4

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tools.agency_tools import create_agency_tools
from app.agents.tools.job_tools import create_job_tools
from app.agents.tools.migrant_tools import create_migrant_tools
from app.integrations.llm.groq import raise_if_llm_error
from app.modules.chat.services.routing_schemas import QuestionType

logger = logging.getLogger("uvicorn.error")


def create_agent_graph(
    session: AsyncSession,
    model: BaseChatModel,
    system_prompt: str,
    question_types: list[QuestionType],
):
    migration_required = QuestionType.MIGRATION in question_types

    migration_tools: list[BaseTool] = []
    other_tools: list[BaseTool] = []

    if migration_required:
        migration_tools = create_migrant_tools(session)

    if QuestionType.AGENCY in question_types:
        other_tools.extend(create_agency_tools(session))

    if QuestionType.JOB in question_types:
        other_tools.extend(create_job_tools(session))

    model_with_tools = (
        model.bind_tools(other_tools)
        if other_tools
        else model
    )

    effective_system_prompt = system_prompt

    if migration_required:
        effective_system_prompt += """

MIGRATION DOCUMENT VERIFICATION RULES:

- Migration answers must be based only on retrieved official documents.
- Do not use general knowledge to fill missing information.
- Retrieved documents may be irrelevant to the question.
- If relevant information is unavailable, clearly say so.
- Never invent migration fees, procedures, requirements, or legal rules.
- Do not make unsupported claims.
- Clearly distinguish information found in documents from information not found.
"""

    builder = StateGraph(MessagesState)

    async def migration_retrieval_node(state: MessagesState):
        started = perf_counter()

        if not migration_tools:
            raise RuntimeError(
                "Migration document search tool is not configured."
            )

        user_message = next(
            (
                message
                for message in reversed(state["messages"])
                if isinstance(message, HumanMessage)
            ),
            None,
        )

        if user_message is None:
            raise ValueError(
                "No user message found for migration retrieval."
            )

        query = user_message.content

        if not isinstance(query, str):
            raise TypeError(
                "Migration query must be a text message."
            )

        migration_tool = migration_tools[0]
        tool_call_id = f"migration-{uuid4().hex}"

        result = await migration_tool.ainvoke(
            {"query": query}
        )

        tool_call_message = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": migration_tool.name,
                    "args": {"query": query},
                    "id": tool_call_id,
                    "type": "tool_call",
                }
            ],
        )

        tool_result_message = ToolMessage(
            content=json.dumps(
                result,
                ensure_ascii=False,
                default=str,
            ),
            name=migration_tool.name,
            tool_call_id=tool_call_id,
            artifact=result,
        )

        logger.info(
            "Migration retrieval completed in %.3fs",
            perf_counter() - started,
        )

        return {
            "messages": [
                tool_call_message,
                tool_result_message,
            ]
        }

    async def agent_node(state: MessagesState):
        started = perf_counter()

        try:
            response = await model_with_tools.ainvoke(
                [
                    SystemMessage(content=effective_system_prompt),
                    *state["messages"],
                ]
            )
        except Exception as exc:
            raise_if_llm_error(exc)
            raise

        usage = response.usage_metadata or {}

        logger.info(
            "Agent LLM | Time: %.3fs | Input tokens: %s | "
            "Output tokens: %s | Total tokens: %s",
            perf_counter() - started,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            usage.get("total_tokens"),
        )

        return {"messages": [response]}

    builder.add_node("agent", agent_node)

    if migration_required:
        builder.add_node(
            "migration_retrieval",
            migration_retrieval_node,
        )
        builder.add_edge(START, "migration_retrieval")
        builder.add_edge("migration_retrieval", "agent")
    else:
        builder.add_edge(START, "agent")

    if other_tools:
        tool_node = ToolNode(other_tools)

        async def timed_tool_node(state: MessagesState):
            started = perf_counter()

            result = await tool_node.ainvoke(state)

            logger.info(
                "Tool execution completed in %.3fs",
                perf_counter() - started,
            )

            return result

        builder.add_node("tools", timed_tool_node)

        builder.add_conditional_edges(
            "agent",
            tools_condition,
        )

        builder.add_edge("tools", "agent")
    else:
        builder.add_edge("agent", END)

    return builder.compile()
