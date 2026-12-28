"""Automated tests for Phase 4 Auth, Quotas, Profiles, Sessions, and PDF Export.

NOTE: Test-only fake repository classes are clearly marked fixtures used to verify
endpoint wiring, ownership guards, quota enforcement, and ReportLab PDF output.
"""

from typing import Any

from fastapi.testclient import TestClient

from app.api.account import get_supabase_repo as get_account_repo
from app.api.research import get_supabase_repo as get_research_repo
from app.main import app
from app.schemas.research import QualityMetrics, ReportSection, ResearchReport, SourceItem
from app.security.auth import AuthenticatedUser, get_current_user
from app.services.pdf_export import render_report_pdf


class _TestPhase4Repo:
    def __init__(self, *, quota_allowed: bool = True) -> None:
        self.quota_allowed = quota_allowed
        self.profile: dict[str, Any] | None = None
        self.sessions: dict[str, dict[str, Any]] = {
            "s-1": {
                "id": "s-1",
                "user_id": "u-1",
                "title": "Saved RAG Report",
                "research_mode": "web",
                "status": "completed",
            }
        }
        self.report_row: dict[str, Any] = {
            "session_id": "s-1",
            "user_id": "u-1",
            "report_content": ResearchReport(
                title="Saved RAG Report",
                executive_summary="Summary grounded in [W1].",
                sections=[ReportSection(heading="Key Findings", content="Finding detail [W1].")],
                limitations=["Sample test limitation."],
                conflicting_evidence=[],
                conclusion="Grounded conclusion [W1].",
                follow_up_questions=["What about cost?"],
                markdown="# Saved RAG Report",
            ).model_dump(),
            "sources": [
                SourceItem(
                    id="W1",
                    kind="web",
                    title="RAG Study",
                    content="Evidence snippet.",
                    url="https://example.org/rag-study",
                ).model_dump()
            ],
            "quality_metrics": QualityMetrics(
                total_sources=1,
                web_sources=1,
                document_sources=0,
                cited_sources=1,
                citation_coverage_ratio=1.0,
                unsupported_claims_count=0,
                contradictions_count=0,
                retrieval_attempts=1,
                evidence_sufficient=True,
            ).model_dump(),
        }

    async def get_profile(self, *, user_id: str) -> dict[str, Any] | None:
        return self.profile

    async def upsert_profile(
        self, *, user_id: str, display_name: str | None, avatar_url: str | None = None
    ) -> dict[str, Any]:
        self.profile = {"id": user_id, "display_name": display_name, "avatar_url": avatar_url}
        return self.profile

    async def get_today_usage(self, *, user_id: str) -> dict[str, Any]:
        return {
            "usage_date": "2026-12-28",
            "research_requests": 2,
            "embedding_usage": 14,
        }

    async def consume_research_quota(
        self, *, user_id: str, daily_limit: int
    ) -> tuple[bool, int, int]:
        if not self.quota_allowed:
            return False, daily_limit, 0
        return True, 1, max(0, daily_limit - 1)

    async def verify_document_ownership(
        self, *, user_id: str, document_ids: list[str]
    ) -> list[str]:
        return [d for d in document_ids if not d.startswith(f"{user_id}-")]

    async def list_sessions(self, *, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        return [s for s in self.sessions.values() if s["user_id"] == user_id]

    async def get_session(self, *, session_id: str, user_id: str) -> dict[str, Any] | None:
        s = self.sessions.get(session_id)
        return s if s and s["user_id"] == user_id else None

    async def delete_session(self, *, session_id: str, user_id: str) -> bool:
        if await self.get_session(session_id=session_id, user_id=user_id):
            del self.sessions[session_id]
            return True
        return False

    async def get_latest_report(self, *, session_id: str, user_id: str) -> dict[str, Any] | None:
        if session_id == "s-1" and user_id == "u-1":
            return self.report_row
        return None

    async def list_messages(self, *, session_id: str, user_id: str) -> list[dict[str, Any]]:
        return []


def test_pdf_export_generates_valid_pdf_bytes() -> None:
    report = ResearchReport(
        title="Agentic Research Report",
        executive_summary="Grounded summary [W1, D1].",
        sections=[ReportSection(heading="Analysis", content="Detailed content [W1].")],
        limitations=["Scope limited to retrieved sources."],
        conflicting_evidence=["Source A differs from Source B."],
        conclusion="Balanced conclusion [D1].",
    )
    sources = [
        SourceItem(id="W1", kind="web", title="Web Ref", content="Text", url="https://example.org"),
        SourceItem(id="D1", kind="document", title="paper.pdf", content="Text", page_number=4),
    ]
    metrics = QualityMetrics(
        total_sources=2,
        web_sources=1,
        document_sources=1,
        cited_sources=2,
        citation_coverage_ratio=1.0,
        unsupported_claims_count=0,
        contradictions_count=1,
        retrieval_attempts=1,
        evidence_sufficient=True,
    )
    pdf = render_report_pdf(report=report, sources=sources, quality_metrics=metrics)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000


def test_protected_account_and_research_routes_require_auth() -> None:
    client = TestClient(app)
    for method, path in [
        ("get", "/api/v1/profile"),
        ("get", "/api/v1/usage"),
        ("get", "/api/v1/sessions"),
        ("post", "/api/v1/research/run"),
    ]:
        if method == "post":
            resp = client.post(path, json={"query": "test", "mode": "web"})
        else:
            resp = client.get(path)
        assert resp.status_code == 401


def test_profile_usage_sessions_and_pdf_endpoint() -> None:
    repo = _TestPhase4Repo()
    user = AuthenticatedUser(id="u-1", email="alice@example.com", display_name="Alice")
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_account_repo] = lambda: repo
    app.dependency_overrides[get_research_repo] = lambda: repo
    try:
        client = TestClient(app)

        # Profile read & update
        assert client.get("/api/v1/profile").json()["display_name"] == "Alice"
        upd = client.patch("/api/v1/profile", json={"display_name": "Alice Mercer"})
        assert upd.status_code == 200
        assert upd.json()["display_name"] == "Alice Mercer"

        # Usage
        usage = client.get("/api/v1/usage").json()
        assert usage["research_requests"] == 2
        assert usage["remaining_requests"] == 1
        assert usage["research_limit"] == 3

        # Sessions & PDF export
        sessions = client.get("/api/v1/sessions").json()
        assert len(sessions) == 1
        detail = client.get("/api/v1/sessions/s-1").json()
        assert detail["report"]["title"] == "Saved RAG Report"

        pdf_resp = client.post("/api/v1/research/sessions/s-1/export-pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF-")

        # Delete session
        assert client.delete("/api/v1/sessions/s-1").json()["deleted"] is True
        assert client.get("/api/v1/sessions/s-1").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_quota_limit_and_document_ownership_enforcement() -> None:
    user = AuthenticatedUser(id="u-1", email="alice@example.com")
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        client = TestClient(app)

        # Cross-user document_id must return 403
        app.dependency_overrides[get_research_repo] = lambda: _TestPhase4Repo(quota_allowed=True)
        resp_forbidden = client.post(
            "/api/v1/research/run",
            json={"query": "Read someone else doc", "mode": "document", "document_ids": ["u-2-secret"]},
        )
        assert resp_forbidden.status_code == 403

        # Exhausted quota must return 429
        app.dependency_overrides[get_research_repo] = lambda: _TestPhase4Repo(quota_allowed=False)
        resp_quota = client.post(
            "/api/v1/research/run",
            json={"query": "Exceed daily limit", "mode": "web"},
        )
        assert resp_quota.status_code == 429
    finally:
        app.dependency_overrides.clear()
