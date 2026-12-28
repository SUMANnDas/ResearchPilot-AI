"""Agent 5: Report Writer node with verified reference rendering and transparent metrics."""

from collections.abc import Awaitable, Callable

from app.graphs.state import ResearchState
from app.prompts.research_prompts import WRITER_SYSTEM
from app.providers.protocols import StructuredLLMProvider
from app.schemas.research import (
    ProgressEvent,
    QualityMetrics,
    ResearchReport,
    SourceItem,
    VerificationResult,
)
from app.security.untrusted import (
    extract_citation_ids,
    format_sources_for_prompt,
    strip_invalid_citations,
)


def _render_references(sources: list[SourceItem]) -> str:
    """Render deterministic, non-fabricated reference section from real sources."""
    if not sources:
        return "_No external sources were retrieved for this report._"

    lines: list[str] = []
    for source in sources:
        if source.kind == "document":
            page_info = f", p. {source.page_number}" if source.page_number is not None else ""
            lines.append(f"- **[{source.id}]** *(Document)* {source.title}{page_info}")
        else:
            url_part = f" — {source.url}" if source.url else ""
            lines.append(f"- **[{source.id}]** *(Web)* {source.title}{url_part}")
    return "\n".join(lines)


def _build_body_markdown(report: ResearchReport) -> str:
    """Assemble report body Markdown without the References section."""
    parts: list[str] = [f"# {report.title}", "", "## Executive Summary", report.executive_summary]

    for section in report.sections:
        parts.extend(["", f"## {section.heading}", section.content])

    if report.conflicting_evidence:
        parts.extend(["", "## Conflicting Evidence"])
        parts.extend(f"- {item}" for item in report.conflicting_evidence)

    if report.limitations:
        parts.extend(["", "## Limitations"])
        parts.extend(f"- {item}" for item in report.limitations)

    parts.extend(["", "## Conclusion", report.conclusion])
    return "\n".join(parts).strip()


def _build_markdown(body_markdown: str, sources: list[SourceItem]) -> str:
    """Append verified references to the report body Markdown."""
    return f"{body_markdown}\n\n## References\n{_render_references(sources)}".strip()


def _compute_quality_metrics(
    *,
    body_markdown: str,
    sources: list[SourceItem],
    verification: VerificationResult,
    retrieval_attempts: int,
) -> QualityMetrics:
    """Compute transparent, measurable grounding metrics from body citations only."""
    valid_ids = {s.id for s in sources}
    cited_ids = [cid for cid in extract_citation_ids(body_markdown) if cid in valid_ids]
    total = len(sources)
    cited_count = len(set(cited_ids))
    coverage = round(cited_count / total, 2) if total > 0 else 0.0

    return QualityMetrics(
        total_sources=total,
        web_sources=sum(1 for s in sources if s.kind == "web"),
        document_sources=sum(1 for s in sources if s.kind == "document"),
        cited_sources=cited_count,
        citation_coverage_ratio=coverage,
        unsupported_claims_count=len(verification.unsupported_claims),
        contradictions_count=len(verification.contradictions),
        retrieval_attempts=max(1, retrieval_attempts),
        evidence_sufficient=verification.is_sufficient,
    )


def make_writer_node(
    llm: StructuredLLMProvider,
) -> Callable[[ResearchState], Awaitable[dict[str, object]]]:
    """Create the Report Writer LangGraph node."""

    async def writer_node(state: ResearchState) -> dict[str, object]:
        plan = state["plan"]
        sources = state.get("sources", [])
        analysis = state["analysis"]
        verification = state["verification"]
        attempt = state.get("retrieval_attempts", 1)

        valid_ids = {s.id for s in sources}
        sources_block = format_sources_for_prompt(sources)

        user_prompt = (
            f"Research objective: {plan.objective}\n"
            f"Mode: {state['mode']}\n"
            f"Subtopics: {', '.join(plan.subtopics)}\n"
            f"Available citation IDs: {', '.join(sorted(valid_ids)) if valid_ids else 'NONE'}\n\n"
            f"Analyst synthesis:\n{analysis.summary}\n\n"
            f"Findings:\n"
            + "\n".join(
                f"- [{f.evidence_type}] {f.claim} (citations: {', '.join(f.citation_ids) or 'none'})"
                for f in analysis.findings
            )
            + f"\n\nVerification summary: {verification.summary}\n"
            f"Unsupported claims to qualify or omit: {', '.join(verification.unsupported_claims) or 'none'}\n"
            f"Contradictions: {', '.join(verification.contradictions) or 'none'}\n\n"
            f"Retrieved sources:\n{sources_block}\n\n"
            "Write the final structured report grounded strictly in the provided sources."
        )

        report = await llm.generate_structured(
            system_prompt=WRITER_SYSTEM,
            user_prompt=user_prompt,
            response_model=ResearchReport,
        )

        # Deterministically strip any fabricated citation IDs before rendering Markdown.
        cleaned_summary = strip_invalid_citations(report.executive_summary, valid_ids)
        cleaned_conclusion = strip_invalid_citations(report.conclusion, valid_ids)
        cleaned_sections = [
            section.model_copy(
                update={"content": strip_invalid_citations(section.content, valid_ids)}
            )
            for section in report.sections
        ]
        report = report.model_copy(
            update={
                "executive_summary": cleaned_summary,
                "sections": cleaned_sections,
                "conclusion": cleaned_conclusion,
            }
        )
        body_markdown = _build_body_markdown(report)
        markdown = _build_markdown(body_markdown, sources)
        report = report.model_copy(update={"markdown": markdown})

        metrics = _compute_quality_metrics(
            body_markdown=body_markdown,
            sources=sources,
            verification=verification,
            retrieval_attempts=attempt,
        )

        events = list(state.get("progress_events", []))
        events.append(
            ProgressEvent(
                node="writer",
                status="Research completed",
                message=(
                    f"Report generated with {metrics.cited_sources} cited sources "
                    f"out of {metrics.total_sources} retrieved."
                ),
                attempt=attempt,
            )
        )

        return {
            "report": report,
            "quality_metrics": metrics,
            "status": "Research completed",
            "progress_events": events,
        }

    return writer_node
