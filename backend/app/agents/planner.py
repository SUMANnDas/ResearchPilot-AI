"""Agent 1: Research Planner node."""

from collections.abc import Awaitable, Callable

from app.graphs.state import ResearchState
from app.prompts.research_prompts import PLANNER_SYSTEM
from app.providers.protocols import StructuredLLMProvider
from app.schemas.research import ProgressEvent, ResearchPlan


def make_planner_node(
    llm: StructuredLLMProvider,
) -> Callable[[ResearchState], Awaitable[dict[str, object]]]:
    """Create the Research Planner LangGraph node."""

    async def planner_node(state: ResearchState) -> dict[str, object]:
        query = state["query"]
        mode = state["mode"]
        doc_count = len(state.get("document_ids", []))

        user_prompt = (
            f"Research objective: {query}\n"
            f"Research mode: {mode}\n"
            f"Selected uploaded documents: {doc_count}\n\n"
            "Produce a focused research plan and concise search queries."
        )

        plan = await llm.generate_structured(
            system_prompt=PLANNER_SYSTEM,
            user_prompt=user_prompt,
            response_model=ResearchPlan,
        )

        # Enforce mode constraints regardless of LLM phrasing.
        plan = plan.model_copy(
            update={
                "requires_web": mode in ("web", "combined"),
                "requires_documents": mode in ("document", "combined"),
            }
        )

        events = list(state.get("progress_events", []))
        events.append(
            ProgressEvent(
                node="planner",
                status="Preparing research plan",
                message=(
                    f"Planned {len(plan.subtopics)} subtopics and "
                    f"{len(plan.search_queries)} search queries for {mode} research."
                ),
                attempt=1,
            )
        )

        return {
            "plan": plan,
            "pending_queries": list(plan.search_queries),
            "queries_executed": list(state.get("queries_executed", [])),
            "retrieval_attempts": 0,
            "status": "Preparing research plan",
            "progress_events": events,
        }

    return planner_node
