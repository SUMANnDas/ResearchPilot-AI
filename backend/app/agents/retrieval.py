"""Agent 2: Retrieval Agent node (web search + document RAG hook + deduplication)."""

import logging
from collections.abc import Awaitable, Callable

from app.graphs.state import ResearchState
from app.providers.protocols import DocumentRetrieverProvider, WebSearchProvider
from app.schemas.research import ProgressEvent, SourceItem

logger = logging.getLogger("researchpilot.agents.retrieval")


def _assign_stable_ids(existing: list[SourceItem], incoming: list[SourceItem]) -> list[SourceItem]:
    """Deduplicate sources and assign stable W1..Wn / D1..Dn citation IDs."""
    merged: list[SourceItem] = list(existing)
    seen_web_urls: set[str] = {s.url.rstrip("/").lower() for s in existing if s.kind == "web" and s.url}
    seen_doc_keys: set[tuple[str | None, int | None, str]] = {
        (s.document_id, s.page_number, s.content[:120].strip().lower())
        for s in existing
        if s.kind == "document"
    }

    web_index = sum(1 for s in existing if s.kind == "web")
    doc_index = sum(1 for s in existing if s.kind == "document")

    for item in incoming:
        if item.kind == "web":
            key = (item.url or "").rstrip("/").lower()
            if not key or key in seen_web_urls:
                continue
            seen_web_urls.add(key)
            web_index += 1
            merged.append(item.model_copy(update={"id": f"W{web_index}"}))
        else:
            doc_key = (item.document_id, item.page_number, item.content[:120].strip().lower())
            if doc_key in seen_doc_keys:
                continue
            seen_doc_keys.add(doc_key)
            doc_index += 1
            merged.append(item.model_copy(update={"id": f"D{doc_index}"}))

    return merged


def make_retrieval_node(
    web_search: WebSearchProvider | None,
    document_retriever: DocumentRetrieverProvider | None = None,
) -> Callable[[ResearchState], Awaitable[dict[str, object]]]:
    """Create the Retrieval Agent LangGraph node."""

    async def retrieval_node(state: ResearchState) -> dict[str, object]:
        plan = state["plan"]
        attempt = state.get("retrieval_attempts", 0) + 1
        executed = list(state.get("queries_executed", []))
        executed_lower = {q.strip().lower() for q in executed}
        warnings = list(state.get("warnings", []))

        raw_queries = state.get("pending_queries") or list(plan.search_queries)
        queries_to_run: list[str] = []
        for q in raw_queries:
            cleaned = q.strip()
            if cleaned and cleaned.lower() not in executed_lower:
                queries_to_run.append(cleaned)
                executed_lower.add(cleaned.lower())

        max_results = state.get("web_search_max_results", 6)
        per_query_results = max(2, min(max_results, 4))
        incoming: list[SourceItem] = []

        if plan.requires_web and queries_to_run:
            if web_search is None:
                warnings.append("Web search provider is not configured for this run.")
            else:
                for q in queries_to_run:
                    try:
                        found = await web_search.search(query=q, max_results=per_query_results)
                        incoming.extend(found)
                        executed.append(q)
                    except Exception as exc:
                        logger.warning("Web search failed for query=%r: %s", q, exc)
                        warnings.append(f"Web search encountered an error for one query: {q[:80]}.")

        if plan.requires_documents and queries_to_run:
            doc_ids = state.get("document_ids", [])
            if document_retriever is None:
                warnings.append(
                    "Document retrieval is not yet enabled (available once RAG indexing is connected)."
                )
            elif doc_ids:
                for q in queries_to_run:
                    try:
                        doc_hits = await document_retriever.retrieve(
                            query=q,
                            document_ids=doc_ids,
                            user_id=state.get("user_id"),
                            limit=5,
                        )
                        incoming.extend(doc_hits)
                        if q not in executed:
                            executed.append(q)
                    except Exception as exc:
                        logger.warning("Document retrieval failed for query=%r: %s", q, exc)
                        warnings.append("Document retrieval encountered an error for one query.")

        existing_sources = list(state.get("sources", []))
        merged_sources = _assign_stable_ids(existing_sources, incoming)
        added_count = len(merged_sources) - len(existing_sources)

        events = list(state.get("progress_events", []))
        events.append(
            ProgressEvent(
                node="retrieval",
                status="Retrieving relevant sources",
                message=(
                    f"Attempt {attempt}: added {added_count} new unique sources "
                    f"({len(merged_sources)} total)."
                ),
                attempt=attempt,
            )
        )

        return {
            "sources": merged_sources,
            "queries_executed": executed,
            "pending_queries": [],
            "retrieval_attempts": attempt,
            "warnings": warnings,
            "status": "Retrieving relevant sources",
            "progress_events": events,
        }

    return retrieval_node
