
import logging

from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.services.rag_service import RAGService

logger = logging.getLogger(__name__)


def create_migrant_tools(session: AsyncSession):
    rag_service = RAGService(session)

    @tool
    async def search_migrant_documents(query: str) -> dict[str, object]:
        """Search approved official Jatri documents for migration-related
        policies, procedures, fees, required documents, and guidelines.

        Evaluate the actual retrieved context before answering.
        A found status does not guarantee relevance or sufficiency.

        Use only relevant evidence from the retrieved documents for
        official migration information. Never invent missing details.
        """
        try:
            if not query or not query.strip():
                return {
                    "status": "not_found",
                    "message": "The search query is empty.",
                    "context": "",
                    "sources": [],
                    "retrieved_count": 0,
                }

            result = await rag_service.retrieve_context(
                query=query.strip(),
                top_k=5,
            )

            if not isinstance(result, dict):
                raise TypeError(
                    "RAG service returned an invalid result."
                )

            context = result.get("context") or ""
            retrieved_count = result.get("retrieved_count", 0)
            raw_sources = result.get("sources") or []

            if not isinstance(context, str):
                context = ""

            if not isinstance(raw_sources, list):
                raw_sources = []

            sources = []
            seen_sources = set()

            for source in raw_sources:
                if not isinstance(source, dict):
                    continue

                document_id = source.get("document_id")
                document_title = source.get("document_title")
                page_number = source.get("page_number")

                if not document_id or not document_title:
                    continue

                try:
                    document_id = int(document_id)
                except (TypeError, ValueError):
                    continue

                try:
                    page_number = int(page_number)
                except (TypeError, ValueError):
                    page_number = None

                title = str(document_title).strip()

                if not title:
                    continue

                key = (document_id, page_number)

                if key in seen_sources:
                    continue

                seen_sources.add(key)

                source_data: dict[str, object] = {
                    "document_id": document_id,
                    "document_title": title,
                }

                if page_number is not None:
                    source_data["page_number"] = page_number

                sources.append(source_data)

            try:
                retrieved_count = int(retrieved_count)
            except (TypeError, ValueError):
                retrieved_count = 0

            if not context.strip():
                logger.info(
                    "Migration retrieval returned no usable context | "
                    "Retrieved chunks: %s",
                    retrieved_count,
                )

                return {
                    "status": "not_found",
                    "message": (
                        "No usable information was retrieved from "
                        "the approved documents. Do not guess."
                    ),
                    "context": "",
                    "sources": [],
                    "retrieved_count": retrieved_count,
                }

            logger.info(
                "Migration retrieval returned context | "
                "Retrieved chunks: %s | Sources: %s | "
                "Context length: %s",
                retrieved_count,
                len(sources),
                len(context),
            )

            return {
                "status": "found",
                "message": (
                    "Evaluate the relevance and sufficiency of the "
                    "retrieved context before answering. Use only "
                    "the source titles and page numbers provided."
                ),
                "context": context,
                "sources": sources,
                "retrieved_count": retrieved_count,
            }

        except Exception:
            logger.exception(
                "Failed to retrieve migrant document information."
            )

            return {
                "status": "error",
                "message": "Document retrieval failed.",
                "context": "",
                "sources": [],
                "retrieved_count": 0,
            }

    return [search_migrant_documents]
