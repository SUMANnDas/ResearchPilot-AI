"""Strongly typed LangGraph state schema for ResearchPilot AI."""

from typing import TypedDict

from app.schemas.research import (
    EvidenceAnalysis,
    ProgressEvent,
    QualityMetrics,
    ResearchMode,
    ResearchPlan,
    ResearchReport,
    SourceItem,
    VerificationResult,
)


class ResearchState(TypedDict, total=False):
    """Shared typed state passed across all 5 LangGraph agent nodes."""

    # Inputs & metadata
    session_id: str
    user_id: str | None
    query: str
    mode: ResearchMode
    document_ids: list[str]
    max_retries: int
    web_search_max_results: int

    # Execution tracking
    retrieval_attempts: int
    queries_executed: list[str]
    pending_queries: list[str]
    status: str
    progress_events: list[ProgressEvent]
    warnings: list[str]

    # Agent outputs
    plan: ResearchPlan
    sources: list[SourceItem]
    analysis: EvidenceAnalysis
    verification: VerificationResult
    report: ResearchReport
    quality_metrics: QualityMetrics
