"""Research execution endpoints (JSON and SSE progress streaming)."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.config import Settings, get_settings
from app.providers.gemini import ProviderConfigurationError
from app.schemas.research import ResearchRequest, ResearchResponse
from app.services.research_service import ResearchService

logger = logging.getLogger("researchpilot.api.research")

router = APIRouter(prefix="/research", tags=["research"])


def get_research_service(settings: Settings = Depends(get_settings)) -> ResearchService:
    """Dependency returning a configured ResearchService."""
    return ResearchService(settings)


@router.post("/run", response_model=ResearchResponse)
async def run_research(
    payload: ResearchRequest,
    service: ResearchService = Depends(get_research_service),
) -> ResearchResponse:
    """Execute the LangGraph research workflow and return the structured report."""
    try:
        return await service.run(payload)
    except ProviderConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Research run failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Research execution failed due to an upstream provider error.",
        ) from exc


@router.post("/stream")
async def stream_research(
    payload: ResearchRequest,
    service: ResearchService = Depends(get_research_service),
) -> StreamingResponse:
    """Stream real-time LangGraph node progress events and the final report via SSE."""
    return StreamingResponse(
        service.stream_sse(payload),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
