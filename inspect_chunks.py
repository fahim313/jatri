import asyncio
from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.documents.models.document import Document
from app.modules.documents.models.document_chunk import DocumentChunk


async def main():
    chunk_ids = [43, 40, 45, 41, 11]

    async with SessionLocal() as session:
        result = await session.execute(
            select(
                DocumentChunk.id,
                Document.title.label("document_title"),
                DocumentChunk.page_number,
                DocumentChunk.chunk_index,
                DocumentChunk.content,
            )
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(DocumentChunk.id.in_(chunk_ids))
            .order_by(DocumentChunk.id)
        )

        for row in result.mappings():
            print(f"\n{'=' * 80}")
            print(f"Chunk ID: {row['id']}")
            print(f"Document: {row['document_title']}")
            print(f"Page: {row['page_number']}")
            print(f"Chunk index: {row['chunk_index']}")
            print(f"\nContent:\n{row['content']}")


asyncio.run(main())
