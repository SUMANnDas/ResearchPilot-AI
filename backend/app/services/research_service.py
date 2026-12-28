"""Service layer executing ResearchPilot AI's LangGraph workflow."""

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator

from app.core.config import Settings
from app.graphs.research_graph import build_research_graph
from app.graphs.state import ResearchState
from app.providers.gemini import GeminiLLMProvider, ProviderConfigurationError
from app.providers.protocols import (
    DocumentRetrieverProvider,
    StructuredLLMProvider,
    WebSearchProvider,
)
from app.providers.tavily import TavilySearchProvider
from app.rag.embeddings import GeminiEmbeddingProvider
from app.rag.retriever import SupabaseDocumentRetriever
from app.repositories.supabase_repo import SupabaseRepository
from app.schemas.research import ProgressEvent, ResearchRequest, ResearchResponse

logger = logging.getLogger("researchpilot.services.research")


class ResearchService:
    """Orchestrates configuration validation, LangGraph execution, and progress streaming."""

    def __init__(
        self,
        settings: Settings,
        *,
        llm: StructuredLLMProvider | None = None,
        web_search: WebSearchProvider | None = None,
        document_retriever: DocumentRetrieverProvider | None = None,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._web_search = web_search
        self._document_retriever = document_retriever

    def _resolve_providers(
        self, mode: str
    ) -> tuple[StructuredLLMProvider, WebSearchProvider | None, DocumentRetrieverProvider | None]:
        llm = self._llm if self._llm is not None else GeminiLLMProvider(self._settings)
        web_search = self._web_search
        if mode in ("web", "combined") and web_search is None:
            web_search = TavilySearchProvider(self._settings)
        doc_retriever = self._document_retriever
        if mode in ("document", "combined") and doc_retriever is None:
            if self._settings.is_supabase_configured and self._settings.is_gemini_configured:
                doc_retriever = SupabaseDocumentRetriever(
                    repo=SupabaseRepository(self._settings),
                    embeddings=GeminiEmbeddingProvider(self._settings),
                )
        return llm, web_search, doc_retriever

    def _initial_state(
        self, request: ResearchRequest, user_id: str | None = None
    ) -> ResearchState:
        session_id = request.session_id or str(uuid.uuid4())
        return {
            "session_id": session_id,
            "user_id": user_id,
            "query": request.query.strip(),
            "mode": request.mode,
            "document_ids": list(request.document_ids[: self._settings.max_documents_per_session]),
            "max_retries": self._settings.max_retrieval_retries,
            "web_search_max_results": self._settings.web_search_max_results,
            "retrieval_attempts": 0,
            "queries_executed": [],
            "pending_queries": [],
            "progress_events": [],
            "warnings": [],
            "sources": [],
        }

    def _to_response(self, state: ResearchState) -> ResearchResponse:
        return ResearchResponse(
            session_id=state["session_id"],
            mode=state["mode"],
            query=state["query"],
            plan=state["plan"],
            report=state["report"],
            sources=state.get("sources", []),
            verification=state["verification"],
            quality_metrics=state["quality_metrics"],
            progress_events=state.get("progress_events", []),
            retrieval_attempts=state.get("retrieval_attempts", 1),
        )

    async def run(
        self, request: ResearchRequest, *, user_id: str | None = None
    ) -> ResearchResponse:
        """Execute the full LangGraph research workflow with a bounded total timeout."""
        llm, web_search, doc_retriever = self._resolve_providers(request.mode)
        graph = build_research_graph(
            llm=llm,
            web_search=web_search,
            document_retriever=doc_retriever,
        )
        initial_state = self._initial_state(request, user_id=user_id)
        recursion_limit = max(12, (self._settings.max_retrieval_retries + 2) * 5)

        try:
            final_state = await asyncio.wait_for(
                graph.ainvoke(initial_state, config={"recursion_limit": recursion_limit}),
                timeout=self._settings.research_timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            logger.warning("Research workflow timed out after %ss", self._settings.research_timeout_seconds)
            raise TimeoutError("Research execution exceeded the allowed time limit.") from exc

        return self._to_response(final_state)

    async def stream_sse(
        self, request: ResearchRequest, *, user_id: str | None = None
    ) -> AsyncIterator[str]:
        """Yield Server-Sent Events directly from real LangGraph node updates."""
        try:
            llm, web_search, doc_retriever = self._resolve_providers(request.mode)
        except ProviderConfigurationError as exc:
            yield _format_sse("error", {"detail": str(exc)})
            return

        graph = build_research_graph(
            llm=llm,
            web_search=web_search,
            document_retriever=doc_retriever,
        )
        state: ResearchState = self._initial_state(request, user_id=user_id)
        emitted_events = 0
        recursion_limit = max(12, (self._settings.max_retrieval_retries + 2) * 5)

        try:
            async with asyncio.timeout(self._settings.research_timeout_seconds):
                async for update_chunk in graph.astream(
                    state,
                    config={"recursion_limit": recursion_limit},
                    stream_mode="updates",
                ):
                    for node_name, node_delta in update_chunk.items():
                        if not isinstance(node_delta, dict):
                            continue
                        state.update(node_delta)  # type: ignore[typeddict-item]
                        events = state.get("progress_events", [])
                        while emitted_events < len(events):
                            evt: ProgressEvent = events[emitted_events]
                            emitted_events += 1
                            yield _format_sse("progress", evt.model_dump())
                        if node_name == "writer" and "report" in state:
                            yield _format_sse("result", self._to_response(state).model_dump())
        except TimeoutError:
            yield _format_sse(
                "error",
                {"detail": "Research execution exceeded the allowed time limit."},
            )
        except Exception:
            logger.exception("Error while streaming research workflow")
            yield _format_sse(
                "error",
                {"detail": "Research workflow failed while processing your request."},
            )


def _format_sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
