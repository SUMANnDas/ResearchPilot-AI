"""Agent 3: Research Analyst node."""

from collections.abc import Awaitable, Callable

from app.graphs.state import ResearchState
from app.prompts.research_prompts import ANALYST_SYSTEM
from app.providers.protocols import StructuredLLMProvider
from app.schemas.research import EvidenceAnalysis, ProgressEvent
from app.security.untrusted import format_sources_for_prompt


def make_analyst_node(
    llm: StructuredLLMProvider,
) -> Callable[[ResearchState], Awaitable[dict[str, object]]]:
    """Create the Research Analyst LangGraph node."""

    async def analyst_node(state: ResearchState) -> dict[str, object]:
        plan = state["plan"]
        sources = state.get("sources", [])
        attempt = state.get("retrieval_attempts", 1)

        sources_block = format_sources_for_prompt(sources)
        valid_ids = [s.id for s in sources]

        user_prompt = (
            f"Research objective: {plan.objective}\n"
            f"Mode: {state['mode']}\n"
            f"Subtopics: {', '.join(plan.subtopics)}\n"
            f"Available citation IDs: {', '.join(valid_ids) if valid_ids else 'NONE'}\n\n"
            f"Retrieved sources:\n{sources_block}\n\n"
            "Analyze and organize the evidence. Clearly separate direct evidence, synthesis, and uncertainty."
        )

        analysis = await llm.generate_structured(
            system_prompt=ANALYST_SYSTEM,
            user_prompt=user_prompt,
            response_model=EvidenceAnalysis,
        )

        # Strip any hallucinated citation IDs from findings before verification.
        valid_set = set(valid_ids)
        cleaned_findings = [
            f.model_copy(update={"citation_ids": [cid for cid in f.citation_ids if cid in valid_set]})
            for f in analysis.findings
        ]
        analysis = analysis.model_copy(update={"findings": cleaned_findings})

        events = list(state.get("progress_events", []))
        events.append(
            ProgressEvent(
                node="analyst",
                status="Analyzing evidence",
                message=(
                    f"Synthesized {len(analysis.findings)} findings from {len(sources)} sources "
                    f"({len(analysis.conflicts)} conflicts, {len(analysis.gaps)} gaps noted)."
                ),
                attempt=attempt,
            )
        )

        return {
            "analysis": analysis,
            "status": "Analyzing evidence",
            "progress_events": events,
        }

    return analyst_node
