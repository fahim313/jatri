from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.integrations.embeddings.client import EmbeddingClient


@lru_cache
def get_embedding_client() -> EmbeddingClient:
    return EmbeddingClient()


EmbeddingDep = Annotated[
    EmbeddingClient,
    Depends(get_embedding_client),
]
