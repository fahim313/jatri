
import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import cast

from langchain_core.messages import AnyMessage, ToolMessage

from app.modules.chat.schemas.chat import (
    AgencyRef,
    ChatReferences,
    JobRef,
    SourceRef,
)

logger = logging.getLogger("uvicorn.error")

JsonDict = dict[str, object]

MAX_SOURCES = 6
MAX_JOBS = 5
MAX_AGENCIES = 5
MAX_DEPTH = 4

ONLY_MENTIONED = True

DOCUMENT_TOOL_HINTS: tuple[str, ...] = (
    "document",
    "rag",
    "retriev",
    "knowledge",
    "guide",
    "rule",
    "migrant",
    "policy",
)

SOURCE_TITLE_KEYS: tuple[str, ...] = (
    "document_title",
    "title",
    "filename",
    "file_name",
    "document_name",
    "source_name",
    "source",
)


@dataclass
class _Found:
    """Raw records collected from tool results."""

    sources: list[JsonDict] = field(default_factory=list)
    jobs: list[JsonDict] = field(default_factory=list)
    agencies: list[JsonDict] = field(default_factory=list)

    def total(self) -> int:
        return len(self.sources) + len(self.jobs) + len(self.agencies)


def _as_dict(value: object) -> JsonDict | None:
    if isinstance(value, dict):
        return cast("JsonDict", value)

    return None


def _as_list(value: object) -> list[object] | None:
    if isinstance(value, list):
        return cast("list[object]", value)

    return None


def message_text(content: object) -> str:
    if isinstance(content, str):
        return content

    blocks = _as_list(content)

    if blocks is None:
        return ""

    parts: list[str] = []

    for block in blocks:
        if isinstance(block, str):
            parts.append(block)
            continue

        row = _as_dict(block)

        if row is None:
            continue

        text = row.get("text")

        if isinstance(text, str):
            parts.append(text)

    return "\n".join(parts)


def _norm(text: object) -> str:
    return " ".join(str(text).casefold().split())


def _text(value: object) -> str | None:
    if value is None:
        return None

    return str(value)


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, str) and value.isdigit():
        return int(value)

    return None


def _mentioned(reply_norm: str, *names: object) -> bool:
    for name in names:
        if not name:
            continue

        key = _norm(name)

        if len(key) >= 3 and key in reply_norm:
            return True

    return False


def _loads(text: str) -> object:
    return json.loads(text)


def _parse_payload(message: ToolMessage) -> object:
    artifact: object = getattr(message, "artifact", None)

    if isinstance(artifact, (dict, list)):
        return artifact

    text = message_text(message.content).strip()

    if not text:
        return None

    try:
        return _loads(text)
    except (ValueError, TypeError):
        return None


def _is_agency(row: JsonDict) -> bool:
    return "rl_number" in row or "license_status" in row


def _is_job(row: JsonDict) -> bool:
    if "job_title" in row:
        return True

    return "title" in row and (
        "country" in row or "vacancies" in row or "salary" in row
    )


def _source_title(row: JsonDict) -> str | None:
    for key in SOURCE_TITLE_KEYS:
        value = row.get(key)

        if isinstance(value, str) and value.strip():
            name = value.strip().replace("\\", "/").rsplit("/", 1)[-1]
            return name[:200] or None

    return None


def _collect(
    value: object,
    found: _Found,
    is_document_tool: bool,
    depth: int = 0,
) -> None:
    if depth > MAX_DEPTH:
        return

    items = _as_list(value)

    if items is not None:
        for item in items:
            _collect(item, found, is_document_tool, depth + 1)
        return

    row = _as_dict(value)

    if row is None:
        return

    if _is_agency(row):
        found.agencies.append(row)
        return

    if _is_job(row):
        found.jobs.append(row)
        return

    if (is_document_tool or "document_id" in row) and _source_title(row):
        found.sources.append(row)
        return

    for child in row.values():
        _collect(child, found, is_document_tool, depth + 1)


def _build_sources(rows: list[JsonDict]) -> list[SourceRef]:
    grouped: dict[str, dict[str, object]] = {}

    for row in rows:
        title = _source_title(row)

        if title is None:
            continue

        document_id = _as_int(row.get("document_id"))
        key = (
            f"id:{document_id}"
            if document_id is not None
            else f"title:{_norm(title)}"
        )

        if key not in grouped:
            grouped[key] = {
                "title": title,
                "document_id": document_id,
                "page_numbers": set(),
            }

        page_number = _as_int(row.get("page_number"))

        if page_number is not None:
            pages = grouped[key]["page_numbers"]
            if isinstance(pages, set):
                pages.add(page_number)

    sources: list[SourceRef] = []

    for item in grouped.values():
        pages = item["page_numbers"]

        page_numbers = (
            sorted(pages) if isinstance(pages, set) else []
        )

        sources.append(
            SourceRef(
                title=str(item["title"]),
                document_id=(
                    item["document_id"]
                    if isinstance(item["document_id"], int)
                    else None
                ),
                page_numbers=page_numbers,
            )
        )

        if len(sources) >= MAX_SOURCES:
            break

    return sources


def _build_jobs(
    rows: list[JsonDict],
    reply_norm: str,
) -> list[JobRef]:
    jobs: list[JobRef] = []
    seen: set[int] = set()

    for row in rows:
        status = row.get("status")

        if status is not None and str(status).strip().lower() != "published":
            continue

        job_id = _as_int(row.get("id"))

        if job_id is None or job_id in seen:
            continue

        job_title = _text(row.get("job_title") or row.get("title"))

        if ONLY_MENTIONED and not _mentioned(reply_norm, job_title):
            continue

        seen.add(job_id)

        jobs.append(
            JobRef(
                id=job_id,
                job_title=job_title,
                country=_text(row.get("country")),
            )
        )

        if len(jobs) >= MAX_JOBS:
            break

    return jobs


def _build_agencies(
    rows: list[JsonDict],
    reply_norm: str,
) -> list[AgencyRef]:
    agencies: list[AgencyRef] = []
    seen: set[int] = set()

    for row in rows:
        agency_id = _as_int(row.get("id"))
        name = _text(row.get("name"))

        if agency_id is None or not name or agency_id in seen:
            continue

        rl_number = _text(row.get("rl_number"))

        if ONLY_MENTIONED and not _mentioned(
            reply_norm,
            name,
            rl_number,
        ):
            continue

        seen.add(agency_id)

        agencies.append(
            AgencyRef(
                id=agency_id,
                name=name,
                rl_number=rl_number,
                license_status=_text(row.get("license_status")),
                license_expiry=_text(row.get("license_expiry")),
            )
        )

        if len(agencies) >= MAX_AGENCIES:
            break

    return agencies


def build_references(
    messages: Sequence[AnyMessage],
    reply: str,
) -> ChatReferences:
    """Build references from tool results relevant to the final reply."""

    found = _Found()
    tool_names: list[str] = []

    for message in messages:
        if not isinstance(message, ToolMessage):
            continue

        name = (message.name or "").lower()
        tool_names.append(name or "?")

        before = found.total()
        payload = _parse_payload(message)

        if payload is not None:
            is_document_tool = any(
                hint in name for hint in DOCUMENT_TOOL_HINTS
            )
            _collect(payload, found, is_document_tool)

        if found.total() == before:
            logger.info(
                "Chat references | nothing matched | tool=%s | preview=%r",
                name or "?",
                message_text(message.content)[:300],
            )

    reply_norm = _norm(reply)

    references = ChatReferences(
        sources=_build_sources(found.sources),
        jobs=_build_jobs(found.jobs, reply_norm),
        agencies=_build_agencies(found.agencies, reply_norm),
    )

    logger.info(
        "Chat references | tools=%s | "
        "collected_sources=%d | matched_sources=%d | "
        "jobs=%d | agencies=%d",
        tool_names,
        len(found.sources),
        len(references.sources),
        len(references.jobs),
        len(references.agencies),
    )

    return references
