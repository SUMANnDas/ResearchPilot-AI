"""Protected account, profile, usage quota, and saved session endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.repositories.supabase_repo import SupabaseRepository
from app.schemas.account import (
    DeleteSessionResponse,
    FollowUpMessage,
    ProfileResponse,
    ProfileUpdateRequest,
    SessionDetailResponse,
    SessionSummary,
    UsageResponse,
)
from app.schemas.research import QualityMetrics, ResearchReport, SourceItem
from app.security.auth import AuthenticatedUser, get_current_user

router = APIRouter(tags=["account"])


def get_supabase_repo(settings: Settings = Depends(get_settings)) -> SupabaseRepository:
    return SupabaseRepository(settings)


def _to_session_summary(row: dict[str, object]) -> SessionSummary:
    return SessionSummary(
        id=str(row["id"]),
        title=str(row["title"]),
        research_mode=str(row["research_mode"]),  # type: ignore[arg-type]
        status=str(row.get("status") or "completed"),  # type: ignore[arg-type]
        created_at=str(row["created_at"]) if row.get("created_at") else None,
        updated_at=str(row["updated_at"]) if row.get("updated_at") else None,
    )


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> ProfileResponse:
    """Return the authenticated user's profile (separate from document metadata)."""
    row = await repo.get_profile(user_id=user.id)
    if row is None:
        return ProfileResponse(
            id=user.id,
            display_name=user.display_name,
            avatar_url=user.avatar_url,
            email=user.email,
        )
    return ProfileResponse(
        id=user.id,
        display_name=row.get("display_name") or user.display_name,
        avatar_url=row.get("avatar_url") or user.avatar_url,
        email=user.email,
        created_at=str(row["created_at"]) if row.get("created_at") else None,
        updated_at=str(row["updated_at"]) if row.get("updated_at") else None,
    )


@router.patch("/profile", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> ProfileResponse:
    """Update the user's preferred display name."""
    cleaned = payload.display_name.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name cannot be blank.",
        )
    row = await repo.upsert_profile(
        user_id=user.id,
        display_name=cleaned,
        avatar_url=user.avatar_url,
    )
    return ProfileResponse(
        id=user.id,
        display_name=row.get("display_name"),
        avatar_url=row.get("avatar_url"),
        email=user.email,
        created_at=str(row["created_at"]) if row.get("created_at") else None,
        updated_at=str(row["updated_at"]) if row.get("updated_at") else None,
    )


@router.get("/usage", response_model=UsageResponse)
async def get_usage(
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> UsageResponse:
    """Return today's real server-tracked usage and configured limits."""
    row = await repo.get_today_usage(user_id=user.id)
    used = int(row.get("research_requests") or 0)
    limit = settings.max_research_requests_per_day
    return UsageResponse(
        usage_date=str(row["usage_date"]),
        research_requests=used,
        research_limit=limit,
        remaining_requests=max(0, limit - used),
        embedding_usage=int(row.get("embedding_usage") or 0),
        max_upload_size_mb=settings.max_upload_size_mb,
        max_documents_per_session=settings.max_documents_per_session,
    )


@router.get("/sessions", response_model=list[SessionSummary])
async def list_sessions(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> list[SessionSummary]:
    """List saved research sessions owned by the authenticated user."""
    rows = await repo.list_sessions(user_id=user.id)
    return [_to_session_summary(row) for row in rows]


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session_detail(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> SessionDetailResponse:
    """Load a saved research session, its latest report, sources, and follow-up messages."""
    session_row = await repo.get_session(session_id=session_id, user_id=user.id)
    if session_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research session not found.",
        )

    report_row = await repo.get_latest_report(session_id=session_id, user_id=user.id)
    report = (
        ResearchReport.model_validate(report_row["report_content"])
        if report_row and report_row.get("report_content")
        else None
    )
    sources = (
        [SourceItem.model_validate(s) for s in report_row.get("sources", [])]
        if report_row
        else []
    )
    metrics = (
        QualityMetrics.model_validate(report_row["quality_metrics"])
        if report_row and report_row.get("quality_metrics")
        else None
    )

    msg_rows = await repo.list_messages(session_id=session_id, user_id=user.id)
    messages = [
        FollowUpMessage(
            id=str(m["id"]),
            session_id=str(m["session_id"]),
            role=str(m["role"]),  # type: ignore[arg-type]
            content=str(m["content"]),
            created_at=str(m["created_at"]) if m.get("created_at") else None,
        )
        for m in msg_rows
    ]

    return SessionDetailResponse(
        session=_to_session_summary(session_row),
        report=report,
        sources=sources,
        quality_metrics=metrics,
        messages=messages,
    )


@router.delete("/sessions/{session_id}", response_model=DeleteSessionResponse)
async def delete_session(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> DeleteSessionResponse:
    """Delete a user-owned research session and its reports/messages."""
    deleted = await repo.delete_session(session_id=session_id, user_id=user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research session not found.",
        )
    return DeleteSessionResponse(deleted=True, session_id=session_id)
