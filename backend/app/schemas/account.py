"""Pydantic schemas for profiles, usage quotas, saved sessions, and follow-up chat."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.research import (
    QualityMetrics,
    ResearchMode,
    ResearchReport,
    SourceItem,
)

SessionStatus = Literal["created", "running", "completed", "failed"]


class ProfileResponse(BaseModel):
    """User account profile (strictly separate from document metadata)."""

    id: str
    display_name: str | None = None
    avatar_url: str | None = None
    email: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ProfileUpdateRequest(BaseModel):
    """Editable user profile fields."""

    display_name: str = Field(min_length=1, max_length=80)


class UsageResponse(BaseModel):
    """Real daily usage tracking and server-enforced limits."""

    usage_date: str
    research_requests: int = Field(ge=0)
    research_limit: int = Field(ge=1)
    remaining_requests: int = Field(ge=0)
    embedding_usage: int = Field(ge=0)
    max_upload_size_mb: int = Field(ge=1)
    max_documents_per_session: int = Field(ge=1)


class SessionSummary(BaseModel):
    """Lightweight session record for dashboard and history lists."""

    id: str
    title: str
    research_mode: ResearchMode
    status: SessionStatus
    created_at: str | None = None
    updated_at: str | None = None


class FollowUpMessage(BaseModel):
    """Conversation message linked to a research session."""

    id: str
    session_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: str | None = None


class SessionDetailResponse(BaseModel):
    """Full saved research session including report, sources, and messages."""

    session: SessionSummary
    report: ResearchReport | None = None
    sources: list[SourceItem] = Field(default_factory=list)
    quality_metrics: QualityMetrics | None = None
    messages: list[FollowUpMessage] = Field(default_factory=list)


class FollowUpRequest(BaseModel):
    """User follow-up question referencing a saved research session."""

    question: str = Field(min_length=2, max_length=1500)


class FollowUpAnswer(BaseModel):
    """Structured follow-up LLM output grounded in session report and sources."""

    answer: str = Field(description="Concise grounded answer with inline [W*]/[D*] citations.")
    citation_ids: list[str] = Field(default_factory=list)
    limitations: str | None = Field(default=None, description="Explicit caveat if evidence is limited.")


class DeleteSessionResponse(BaseModel):
    """Confirmation after deleting a research session."""

    deleted: bool
    session_id: str
