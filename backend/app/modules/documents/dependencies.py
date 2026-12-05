from typing import Annotated

from fastapi import Depends

from app.core.dependencies import RedisDep
from app.core.rate_limiter import consume_rate_limit
from app.db.session import SessionDep
from app.integrations.embeddings.client import GeminiEmbeddingClient
from app.integrations.embeddings.dependencies import get_embedding_client
from app.modules.auth.dependencies import AdminUserDep
from app.modules.documents.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)
from app.modules.documents.repositories.document_repository import (
    DocumentRepository,
)
from app.modules.documents.services.document_service import DocumentService


def get_document_service(
    session: SessionDep,
    embedding_client: Annotated[
        GeminiEmbeddingClient,
        Depends(get_embedding_client),
    ],
) -> DocumentService:
    document_repository = DocumentRepository(session)
    chunk_repository = DocumentChunkRepository(session)

    return DocumentService(
        document_repository=document_repository,
        chunk_repository=chunk_repository,
        embedding_client=embedding_client,
    )


DocumentServiceDep = Annotated[
    DocumentService,
    Depends(get_document_service),
]

async def enforce_document_upload_rate_limit(
    redis: RedisDep,
    current_user: AdminUserDep,
) -> None:
    await consume_rate_limit(
        redis=redis,
        key=f"jatri:rate_limit:document_upload:{current_user.id}",
        limit=5,
        window_seconds=3600,
    )


DocumentUploadRateLimitDep = Annotated[
    None,
    Depends(enforce_document_upload_rate_limit),
]