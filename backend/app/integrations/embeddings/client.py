import asyncio
import logging
import math
from typing import Literal

import httpx

from app.core.config import settings
from app.core.exceptions.errors import EmbeddingUnavailableError

logger = logging.getLogger(__name__)

EmbeddingTaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]

JINA_URL = "https://api.jina.ai/v1/embeddings"
TASK_MAP = {
    "RETRIEVAL_DOCUMENT": "retrieval.passage",
    "RETRIEVAL_QUERY": "retrieval.query",
}

BATCH_SIZE = 50
MAX_ATTEMPTS = 3
BASE_RETRY_DELAY_SECONDS = 1.0
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
REQUEST_TIMEOUT_SECONDS = 30.0


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0:
        return vector
    return [v / norm for v in vector]


class EmbeddingClient:
    def __init__(self) -> None:
        api_key = settings.JINA_API_KEY.get_secret_value()
        if not api_key:
            raise EmbeddingUnavailableError()

        self.client = httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )
        self.model = settings.EMBEDDING_MODEL
        self.dimension = settings.EMBEDDING_DIMENSION

    async def embed_texts(
        self,
        texts: list[str],
        task_type: EmbeddingTaskType = "RETRIEVAL_DOCUMENT",
    ) -> list[list[float]]:
        if not texts:
            return []
        if task_type not in TASK_MAP:
            raise ValueError("Unsupported embedding task type.")
        if any(not t.strip() for t in texts):
            raise ValueError("Input texts must not be empty.")

        embeddings: list[list[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start : start + BATCH_SIZE]
            embeddings.extend(await self._embed_batch(batch, task_type))

        if len(embeddings) != len(texts):
            logger.error("Embedding count mismatch.")
            raise EmbeddingUnavailableError()
        return embeddings

    async def _embed_batch(
        self,
        batch: list[str],
        task_type: EmbeddingTaskType,
    ) -> list[list[float]]:
        payload = {
            "model": self.model,
            "task": TASK_MAP[task_type],
            "dimensions": self.dimension,
            "normalized": True,
            "input": batch,
        }

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await self.client.post(JINA_URL, json=payload)
                response.raise_for_status()
                return self._parse_response(response.json(), len(batch))

            except EmbeddingUnavailableError:
                raise

            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code not in RETRYABLE_STATUS_CODES or attempt == MAX_ATTEMPTS:
                    logger.exception(
                        "Embedding API failed with status %s: %s",
                        code,
                        exc.response.text[:300],
                    )
                    raise EmbeddingUnavailableError() from exc
                await self._wait_before_retry(attempt, f"status {code}")

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                if attempt == MAX_ATTEMPTS:
                    logger.exception(
                        "Embedding request timed out or connection failed."
                    )
                    raise EmbeddingUnavailableError() from exc
                await self._wait_before_retry(attempt, type(exc).__name__)

            except Exception as exc:
                logger.exception("Embedding generation failed.")
                raise EmbeddingUnavailableError() from exc

        raise EmbeddingUnavailableError()

    def _parse_response(self, data: dict, expected_count: int) -> list[list[float]]:
        items = data.get("data") or []
        if len(items) != expected_count:
            logger.error(
                "Embedding batch size mismatch: expected %s, received %s.",
                expected_count,
                len(items),
            )
            raise EmbeddingUnavailableError()

        items = sorted(items, key=lambda x: x.get("index", 0))
        vectors: list[list[float]] = []

        for item in items:
            vector = item.get("embedding")
            if not vector or len(vector) != self.dimension:
                logger.error(
                    "Unexpected embedding dimension: expected %s.", self.dimension
                )
                raise EmbeddingUnavailableError()
            if not all(math.isfinite(v) for v in vector):
                logger.error("Embedding response contained non-finite values.")
                raise EmbeddingUnavailableError()
            vectors.append(_normalize(list(vector)))

        return vectors

    @staticmethod
    async def _wait_before_retry(attempt: int, reason: str) -> None:
        delay = BASE_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
        logger.warning(
            "Embedding request failed (%s). Retrying in %.1f s (%s/%s).",
            reason,
            delay,
            attempt,
            MAX_ATTEMPTS,
        )
        await asyncio.sleep(delay)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self.embed_texts(texts, "RETRIEVAL_DOCUMENT")

    async def embed_query(self, text: str) -> list[float]:
        return (await self.embed_texts([text], "RETRIEVAL_QUERY"))[0]
