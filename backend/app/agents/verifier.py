"""Agent 4: Evidence Verification Agent node."""

from collections.abc import Awaitable, Callable

from app.graphs.state import ResearchState
from app.prompts.research_prompts import VERIFIER_SYSTEM
from app.providers.protocols import StructuredLLMProvider
from app.schemas.research import ProgressEvent, VerificationResult
from app.security.untrusted import format_sources_for_prompt, validate_citation_ids


def make_verifier_node(
    llm: StructuredLLMProvider,
) -> Callable[[ResearchState], Awaitable[dict[str, object]]]:
    """Create the Evidence Verification LangGraph node."""

    async def verifier_node(state: ResearchState) -> dict[str, object]:
        plan = state["plan"]
        sources = state.get("sources", [])
        analysis = state["analysis"]
        attempt = state.get("retrieval_attempts", 1)
        max_retries = state.get("max_retries", 2)
        executed = state.get("queries_executed", [])
        executed_lower = {q.strip().lower() for q in executed}

        valid_ids = {s.id for s in sources}
        referenced_ids: list[str] = []
        for finding in analysis.findings:
            referenced_ids.extend(finding.citation_ids)
        _, invalid_from_analysis = validate_citation_ids(referenced_ids, valid_ids)

        sources_block = format_sources_for_prompt(sources)
        findings_text = "\n".join(
            f"- [{f.evidence_type}] {f.claim} (citations: {', '.join(f.citation_ids) or 'none'})"
            for f in analysis.findings
        ) or "- No findings extracted."

        user_prompt = (
            f"Research objective: {plan.objective}\n"
            f"Prior queries executed: {', '.join(executed) or 'none'}\n"
            f"Retrieval attempt: {attempt} of {max_retries + 1}\n"
            f"Available citation IDs: {', '.join(sorted(valid_ids)) if valid_ids else 'NONE'}\n\n"
            f"Analyst summary:\n{analysis.summary}\n\n"
            f"Analyst findings:\n{findings_text}\n\n"
            f"Noted gaps: {', '.join(analysis.gaps) or 'none'}\n"
            f"Noted conflicts: {', '.join(analysis.conflicts) or 'none'}\n\n"
            f"Retrieved sources:\n{sources_block}\n\n"
            "Verify evidence grounding and decide if additional retrieval is needed."
        )

        verification = await llm.generate_structured(
            system_prompt=VERIFIER_SYSTEM,
            user_prompt=user_prompt,
            response_model=VerificationResult,
        )

        # Merge deterministic citation checks and remove duplicate follow-up queries.
        combined_invalid = list(
            dict.fromkeys([*invalid_from_analysis, *verification.invalid_citations])
        )
        fresh_queries = [
            q.strip()
            for q in verification.follow_up_queries
            if q.strip() and q.strip().lower() not in executed_lower
        ]

        # If no sources exist at all and we still have retries, mark insufficient only if follow-up queries exist.
        can_retry = attempt <= max_retries
        is_sufficient = verification.is_sufficient
        if not sources and can_retry and not fresh_queries:
            fresh_queries = [plan.objective]
            is_sufficient = False
        if not fresh_queries and not is_sufficient and sources:
            # No new queries to try — avoid a wasted retry loop.
            is_sufficient = True

        verification = verification.model_copy(
            update={
                "is_sufficient": is_sufficient,
                "invalid_citations": combined_invalid,
                "follow_up_queries": fresh_queries,
            }
        )

        will_retry = (not verification.is_sufficient) and can_retry and bool(fresh_queries)
        action_note = (
            f"Requesting follow-up retrieval ({len(fresh_queries)} new queries)."
            if will_retry
            else "Proceeding to final report generation."
        )

        events = list(state.get("progress_events", []))
        events.append(
            ProgressEvent(
                node="verifier",
                status="Checking citation support",
                message=(
                    f"{len(verification.supported_claims)} supported, "
                    f"{len(verification.unsupported_claims)} unsupported claims detected. "
                    f"{action_note}"
                ),
                attempt=attempt,
            )
        )

        return {
            "verification": verification,
            "pending_queries": fresh_queries if will_retry else [],
            "status": "Checking citation support",
            "progress_events": events,
        }

    return verifier_node
