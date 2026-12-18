
import logging
import re
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.embeddings.dependencies import get_embedding_client
from app.integrations.llm.dependencies import get_chat_model
from app.modules.documents.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)
from app.rag.schemas import RetrievedChunk

logger = logging.getLogger("uvicorn.error")


class HybridSearchService:
    RRF_K = 60

    MIN_VECTOR_SIMILARITY = 0.55
    MIN_KEYWORD_SCORE = 0.05

    MAX_KEYWORD_TERMS = 6

    def __init__(self, session: AsyncSession):
        self.repository = DocumentChunkRepository(session)
        self.embedding_client = get_embedding_client()
        self.chat_model = get_chat_model()

    async def _normalize_query(self, query: str) -> list[str]:
        prompt = f"""
You are a multilingual search query normalizer.

Convert the user's query into concise English search keywords.

Rules:
- Understand Bangla, Banglish, and English.
- Preserve the original meaning and search intent.
- Return only important content-bearing keywords.
- Include relevant synonyms when useful.
- Return at most {self.MAX_KEYWORD_TERMS} keywords.
- Separate keywords with commas.
- Do not provide explanations or sentences.
- Do not invent information.

User query:
{query}
"""

        try:
            response = await self.chat_model.ainvoke(prompt)
            content = response.content

            if not isinstance(content, str):
                content = str(content)

            terms = re.findall(r"[A-Za-z]+", content.lower())

            return list(dict.fromkeys(terms))[:self.MAX_KEYWORD_TERMS]

        except Exception:
            logger.exception("Query normalization failed")
            return []

    async def _search_keywords(
        self,
        terms: list[str],
        candidate_k: int,
    ) -> list[dict]:
        merged_results: dict[int, dict] = {}

        for term in terms:
            results = await self.repository.search_keyword_chunks(
                search_query=term,
                top_k=candidate_k,
            )

            for result in results:
                chunk_id = result["id"]

                existing = merged_results.get(chunk_id)

                if (
                    existing is None
                    or result["keyword_score"] > existing["keyword_score"]
                ):
                    merged_results[chunk_id] = result

        ranked_results = sorted(
            merged_results.values(),
            key=lambda item: item["keyword_score"],
            reverse=True,
        )

        return ranked_results[:candidate_k]

    async def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        query = query.strip()

        if not query:
            return []

        query_embedding = await self.embedding_client.embed_query(query)

        candidate_k = max(top_k * 3, top_k)

        vector_results = await self.repository.search_similar_chunks(
            query_embedding=query_embedding,
            top_k=candidate_k,
        )

        keyword_terms = await self._normalize_query(query)

        keyword_results = await self._search_keywords(
            terms=keyword_terms,
            candidate_k=candidate_k,
        )

        logger.info("RAG QUERY: %s", query)
        logger.info("NORMALIZED KEYWORDS: %s", keyword_terms)

        logger.info(
            "VECTOR RESULTS: %s",
            [
                {
                    "id": item["id"],
                    "document_id": item["document_id"],
                    "score": item["vector_similarity"],
                }
                for item in vector_results
            ],
        )

        logger.info(
            "KEYWORD RESULTS: %s",
            [
                {
                    "id": item["id"],
                    "document_id": item["document_id"],
                    "score": item["keyword_score"],
                }
                for item in keyword_results
            ],
        )

        return self._fuse_results(
            vector_results=vector_results,
            keyword_results=keyword_results,
            top_k=top_k,
        )

    def _fuse_results(
        self,
        vector_results: list[dict],
        keyword_results: list[dict],
        top_k: int,
    ) -> list[RetrievedChunk]:
        fused_results: dict[int, dict] = {}

        for results, score_key in (
            (vector_results, "vector_similarity"),
            (keyword_results, "keyword_score"),
        ):
            for rank, result in enumerate(results, start=1):
                chunk_id = result["id"]

                if chunk_id not in fused_results:
                    fused_results[chunk_id] = {
                        **result,
                        "vector_similarity": None,
                        "keyword_score": None,
                        "rrf_score": 0.0,
                    }

                fused_results[chunk_id][score_key] = result[score_key]
                fused_results[chunk_id]["rrf_score"] += (
                    1 / (self.RRF_K + rank)
                )

        relevant_results = []

        for item in fused_results.values():
            vector_score = item["vector_similarity"]
            keyword_score = item["keyword_score"]

            vector_match = (
                vector_score is not None
                and vector_score >= self.MIN_VECTOR_SIMILARITY
            )

            keyword_match = (
                keyword_score is not None
                and keyword_score >= self.MIN_KEYWORD_SCORE
            )

            if not (vector_match or keyword_match):
                continue

            item["similarity"] = (
                vector_score if vector_score is not None else keyword_score
            )

            relevant_results.append(item)

        ranked_results = sorted(
            relevant_results,
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        final_results = ranked_results[:top_k]

        logger.info(
            "FINAL RANKED RESULTS: %s",
            [
                {
                    "id": item["id"],
                    "document_id": item["document_id"],
                    "vector_similarity": item["vector_similarity"],
                    "keyword_score": item["keyword_score"],
                    "rrf_score": item["rrf_score"],
                }
                for item in final_results
            ],
        )

        return cast(list[RetrievedChunk], final_results)
