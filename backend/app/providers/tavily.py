"""Isolated Tavily web search provider."""

import asyncio
import logging

from tavily import TavilyClient

from app.core.config import Settings
from app.providers.gemini import ProviderConfigurationError
from app.schemas.research import SourceItem

logger = logging.getLogger("researchpilot.providers.tavily")


class TavilySearchProvider:
    """Wrapper around tavily-python returning normalized SourceItem records."""

    def __init__(self, settings: Settings) -> None:
        if not settings.is_tavily_configured:
            raise ProviderConfigurationError(
                "TAVILY_API_KEY is not configured. Set it in backend/.env to run web research."
            )
        self._client = TavilyClient(api_key=settings.tavily_api_key)
        self._timeout_seconds = min(settings.llm_timeout_seconds, 30)

    def _search_sync(self, query: str, max_results: int) -> dict[str, object]:
        return self._client.search(
            query=query,
            search_depth="basic",
            max_results=max_results,
            include_answer=False,
            include_raw_content=False,
        )

    async def search(self, *, query: str, max_results: int) -> list[SourceItem]:
        """Run a bounded Tavily web search off the event loop."""
        try:
            payload = await asyncio.wait_for(
                asyncio.to_thread(self._search_sync, query, max_results),
                timeout=self._timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            logger.warning("Tavily search timed out for query=%r", query)
            raise TimeoutError(f"Web search timed out after {self._timeout_seconds}s.") from exc

        raw_results = payload.get("results", []) if isinstance(payload, dict) else []
        sources: list[SourceItem] = []
        if not isinstance(raw_results, list):
            return sources

        for item in raw_results:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "").strip()
            content = str(item.get("content") or "").strip()
            title = str(item.get("title") or url or "Web Source").strip()
            if not url or not content:
                continue
            score_raw = item.get("score")
            score = float(score_raw) if isinstance(score_raw, (int, float)) else None
            sources.append(
                SourceItem(
                    id="",  # Assigned stably during Retrieval deduplication (W1, W2, ...)
                    kind="web",
                    title=title,
                    content=content,
                    url=url,
                    query=query,
                    score=score,
                )
            )
        return sources
