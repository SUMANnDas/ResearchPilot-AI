"""ReportLab PDF generator for ResearchPilot AI reports."""

import html
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from app.schemas.research import QualityMetrics, ResearchReport, SourceItem


def _escape(text: str) -> str:
    return html.escape(text).replace("\n", "<br/>")


def render_report_pdf(
    *,
    report: ResearchReport,
    sources: list[SourceItem],
    quality_metrics: QualityMetrics | None = None,
) -> bytes:
    """Render a clean, readable PDF document from a structured research report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=report.title,
        author="ResearchPilot AI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RPTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=24,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "RPSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#4F46E5"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "RPHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "RPBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        "RPBullet",
        parent=body_style,
        leftIndent=14,
        spaceAfter=4,
    )
    note_style = ParagraphStyle(
        "RPNote",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#64748B"),
        spaceBefore=8,
    )

    story: list[object] = [
        Paragraph("ResearchPilot AI — Intelligent Research. Reliable Evidence.", subtitle_style),
        Paragraph(_escape(report.title), title_style),
        HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#CBD5E1"), spaceAfter=10),
        Paragraph("Executive Summary", heading_style),
        Paragraph(_escape(report.executive_summary), body_style),
    ]

    for section in report.sections:
        story.append(Paragraph(_escape(section.heading), heading_style))
        for block in section.content.split("\n\n"):
            cleaned = block.strip()
            if cleaned:
                story.append(Paragraph(_escape(cleaned), body_style))

    if report.conflicting_evidence:
        story.append(Paragraph("Conflicting Evidence", heading_style))
        for item in report.conflicting_evidence:
            story.append(Paragraph(f"&bull; {_escape(item)}", bullet_style))

    if report.limitations:
        story.append(Paragraph("Limitations", heading_style))
        for item in report.limitations:
            story.append(Paragraph(f"&bull; {_escape(item)}", bullet_style))

    story.append(Paragraph("Conclusion", heading_style))
    story.append(Paragraph(_escape(report.conclusion), body_style))

    story.append(Paragraph("References", heading_style))
    if not sources:
        story.append(Paragraph("No external sources were retrieved for this report.", body_style))
    else:
        for src in sources:
            if src.kind == "document":
                page_txt = f", p. {src.page_number}" if src.page_number is not None else ""
                line = f"[{src.id}] (Document) {src.title}{page_txt}"
            else:
                url_txt = f" — {src.url}" if src.url else ""
                line = f"[{src.id}] (Web) {src.title}{url_txt}"
            story.append(Paragraph(f"&bull; {_escape(line)}", bullet_style))

    if quality_metrics is not None:
        story.append(Spacer(1, 8))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E2E8F0")))
        metrics_line = (
            f"Grounding Indicators: {quality_metrics.cited_sources}/{quality_metrics.total_sources} "
            f"retrieved sources cited ({int(quality_metrics.citation_coverage_ratio * 100)}%), "
            f"{quality_metrics.unsupported_claims_count} unsupported claims flagged, "
            f"{quality_metrics.contradictions_count} contradictions noted, "
            f"{quality_metrics.retrieval_attempts} retrieval attempt(s). "
            f"{quality_metrics.note}"
        )
        story.append(Paragraph(_escape(metrics_line), note_style))

    doc.build(story)  # type: ignore[arg-type]
    return buffer.getvalue()
