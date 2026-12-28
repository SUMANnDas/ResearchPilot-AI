"""Compiled LangGraph StateGraph for ResearchPilot AI's 5-agent workflow."""

from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.analyst import make_analyst_node
from app.agents.planner import make_planner_node
from app.agents.retrieval import make_retrieval_node
from app.agents.verifier import make_verifier_node
from app.agents.writer import make_writer_node
from app.graphs.state import ResearchState
from app.providers.protocols import (
    DocumentRetrieverProvider,
    StructuredLLMProvider,
    WebSearchProvider,
)


def route_after_verification(state: ResearchState) -> Literal["retrieval", "writer"]:
    """Conditionally loop back to Retrieval if evidence is insufficient and retries remain."""
    verification = state.get("verification")
    attempts = state.get("retrieval_attempts", 1)
    max_retries = state.get("max_retries", 2)
    pending = state.get("pending_queries", [])

    if verification is None:
        return "writer"
    if (not verification.is_sufficient) and attempts <= max_retries and bool(pending):
        return "retrieval"
    return "writer"


def build_research_graph(
    *,
    llm: StructuredLLMProvider,
    web_search: WebSearchProvider | None,
    document_retriever: DocumentRetrieverProvider | None = None,
) -> CompiledStateGraph:
    """Build and compile the stateful 5-agent research workflow graph.

    Flow:
        START -> planner -> retrieval -> analyst -> verifier
                                ▲                      │
                                └─ insufficient/retry ─┘ (max_retries)
                                                       │
                                      sufficient/done ─▼
                                                     writer -> END
    """
    builder = StateGraph(ResearchState)

    builder.add_node("planner", make_planner_node(llm))
    builder.add_node("retrieval", make_retrieval_node(web_search, document_retriever))
    builder.add_node("analyst", make_analyst_node(llm))
    builder.add_node("verifier", make_verifier_node(llm))
    builder.add_node("writer", make_writer_node(llm))

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "retrieval")
    builder.add_edge("retrieval", "analyst")
    builder.add_edge("analyst", "verifier")
    builder.add_conditional_edges(
        "verifier",
        route_after_verification,
        {
            "retrieval": "retrieval",
            "writer": "writer",
        },
    )
    builder.add_edge("writer", END)

    return builder.compile()
