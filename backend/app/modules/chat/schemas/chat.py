
from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=2000,
    )
    conversation_id: int | None = None


class SourceRef(BaseModel):
    title: str
    document_id: int | None = None
    page_numbers: list[int] = Field(default_factory=list)


class JobRef(BaseModel):
    id: int
    job_title: str | None = None
    country: str | None = None


class AgencyRef(BaseModel):
    id: int
    name: str
    rl_number: str | None = None
    license_status: str | None = None
    license_expiry: str | None = None


class ChatReferences(BaseModel):
    sources: list[SourceRef] = Field(default_factory=list)
    jobs: list[JobRef] = Field(default_factory=list)
    agencies: list[AgencyRef] = Field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.sources or self.jobs or self.agencies)


class ChatResponse(ChatReferences):
    conversation_id: int
    reply: str


class ConversationItem(BaseModel):
    id: int
    title: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    extras: ChatReferences | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationHistoryResponse(BaseModel):
    items: list[ConversationItem]
    total: int
    limit: int
    offset: int


class ConversationMessagesResponse(BaseModel):
    conversation_id: int
    items: list[MessageItem]
    total: int
    limit: int
    offset: int
