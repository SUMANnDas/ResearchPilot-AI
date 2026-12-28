"""Health and readiness endpoints."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    """Return basic service health and safe provider readiness flags."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "integrations": {
            "gemini": settings.is_gemini_configured,
            "tavily": settings.is_tavily_configured,
            "supabase": settings.is_supabase_configured,
        },
        "limits": {
            "max_research_requests_per_day": settings.max_research_requests_per_day,
            "max_upload_size_mb": settings.max_upload_size_mb,
            "max_documents_per_session": settings.max_documents_per_session,
            "max_retrieval_retries": settings.max_retrieval_retries,
        },
    }
