from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.integrations.llm.dependencies import get_router_model
from app.integrations.llm.groq import raise_if_llm_error
from app.modules.chat.services.routing_schemas import QuestionRoute

ROUTER_SYSTEM_PROMPT = """
You are the question router for Jatri, a migrant worker assistance platform.

Classify the user's question into one or more of these categories:

1. migration:
   Questions about migration rules, visa requirements, passports,
   travel procedures, migration costs, worker safety, overseas
   employment regulations, migrant documents, uploaded documents,
   document status, document approval or rejection, and document
   verification.

2. agency:
   Questions about recruitment agencies, agency licenses,
   agency contact information, and agency details.

3. job:
   Questions about available jobs, job details, salaries,
   job requirements, and job applications.

4. general:
   General conversation and topics unrelated to Jatri's migration,
   agency, or job services.

Rules:
  - Questions about documents uploaded to Jatri, including their
    content, status, approval, or rejection, must be classified
    as migration.
  - Select every category relevant to the question.
  - A question involving both an agency and migration must include
    both agency and migration.
  - A question involving both a job and migration must include
    both job and migration.
  - A question involving both a job and an agency must include
    both job and agency.
  - Use general only when no other category is relevant.
  - Consider the conversation context when interpreting follow-up
    questions.
  - Do not answer the user's question. Only classify it.
  Output format:
  - Return only valid JSON.
  - Do not include markdown, explanations, or text outside the JSON.
  - The response must follow this JSON structure:
  {
      "question_types": ["agency"],
      "reasoning": "The user is asking about a recruitment agency."
  }
  - question_types must contain one or more of these values:
    migration, agency, job, general.
  - The output must be valid JSON.
"""


class QuestionRouter:
    def __init__(self, model: BaseChatModel | None = None) -> None:
        self.model = (model or get_router_model()).with_structured_output(
            QuestionRoute,
            method="json_mode",
        )

    async def route(
        self,
        question: str,
        conversation_context: str = "",
    ) -> QuestionRoute:
        messages = [
            SystemMessage(content=ROUTER_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Conversation context:\n{conversation_context}\n\n"
                    f"Current user question:\n{question}"
                )
            ),
        ]

        try:
            result = await self.model.ainvoke(messages)
        except Exception as exc:
            raise_if_llm_error(exc)
            raise

        return QuestionRoute.model_validate(result)
