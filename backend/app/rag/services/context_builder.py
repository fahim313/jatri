from app.rag.schemas import RetrievedChunk

MAX_CONTEXT_CHARS = 5000
TRUNCATION_MARKER = "\n[Content truncated to fit context budget.]"
SEPARATOR = "\n\n---\n\n"
EMPTY_CONTEXT = (
    "No relevant information found in the available documents."
)


class ContextBuilder:
    def build(self, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return EMPTY_CONTEXT

        context_parts: list[str] = []
        current_length = 0

        for chunk in chunks:
            content = chunk["content"].strip()

            if not content:
                continue

            source_index = len(context_parts) + 1

            header = (
                f"[Source {source_index}]\n"
                f"Document: {chunk['document_title']}\n"
                f"Page: {chunk['page_number']}\n"
                "Content:\n"
            )

            separator = SEPARATOR if context_parts else ""
            remaining = (
                MAX_CONTEXT_CHARS
                - current_length
                - len(separator)
            )

            if remaining <= len(header):
                break

            available_content_length = remaining - len(header)

            if len(content) > available_content_length:
                marker = TRUNCATION_MARKER
                content_budget = (
                    available_content_length - len(marker)
                )

                if content_budget <= 0:
                    break

                truncated_content = content[:content_budget]

                if " " in truncated_content:
                    truncated_content = truncated_content.rsplit(
                        " ",
                        1,
                    )[0]

                if not truncated_content:
                    break

                source_context = (
                    header
                    + truncated_content
                    + marker
                )

                context_parts.append(source_context)
                break

            source_context = header + content
            context_parts.append(source_context)

            current_length += len(separator) + len(source_context)

        if not context_parts:
            return EMPTY_CONTEXT

        return SEPARATOR.join(context_parts)
