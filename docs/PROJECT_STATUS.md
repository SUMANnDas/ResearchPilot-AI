# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 2 — AI Research Engine** (Code & Automated Tests Complete; awaiting API keys for live test) → Ready for **Phase 3 — Document Intelligence & Hybrid RAG**

## Completed Features

- **Phase 1 — Project Initialization**
  - Monorepo structure, docs, `.env.example`, `.gitignore`, `AGENTS.md`.
  - FastAPI core (`app/main.py`, `app/core/config.py`, `app/api/health.py`, `backend/vercel.json`).
  - Next.js 16.5.3 + TypeScript + Tailwind CSS v4 + `lucide-react` shell.
- **Phase 2 — AI Research Engine**
  - Added dependencies: `langgraph` 1.3.6, `langchain-core` 1.9.7, `langchain-google-genai` 4.6.1, `tavily-python` 0.8.5.
  - Shared Pydantic v2 schemas (`backend/app/schemas/research.py`): `SourceItem`, `ResearchPlan`, `EvidenceAnalysis`, `VerificationResult`, `ResearchReport`, `QualityMetrics`, `ProgressEvent`, `ResearchRequest`, `ResearchResponse`.
  - Security & citation verification (`backend/app/security/untrusted.py`): untrusted-source XML-like delimiter wrapping, control-character sanitization, citation ID extraction/validation, and invalid citation stripping.
  - Versioned prompts (`backend/app/prompts/research_prompts.py`) separated from agent logic.
  - Isolated providers (`backend/app/providers/protocols.py`, `gemini.py`, `tavily.py`) using `ChatGoogleGenerativeAI.with_structured_output(..., method="json_schema")` and bounded timeouts.
  - Typed LangGraph state (`backend/app/graphs/state.py`), 5 specialized agents (`planner.py`, `retrieval.py`, `analyst.py`, `verifier.py`, `writer.py`), and compiled `StateGraph` (`research_graph.py`) with conditional retry routing capped at `max_retrieval_retries` (default 2).
  - Transparent body-only citation coverage metrics (`writer.py`) excluding the auto-generated `## References` section.
  - Service & FastAPI endpoints (`backend/app/services/research_service.py`, `backend/app/api/research.py`): `POST /api/v1/research/run` and `POST /api/v1/research/stream` (SSE progress events directly from LangGraph `stream_mode="updates"`).
  - Automated unit & API tests (`backend/tests/test_research_engine.py`) with clearly marked test-only deterministic fixtures.

## In-Progress Features

- Live end-to-end web research verification (waiting for `backend/.env` with `GEMINI_API_KEY` and `TAVILY_API_KEY`).

## Planned Phases

- **Phase 1:** Project Initialization (done)
- **Phase 2:** AI Research Engine (code & unit tests done; live API run pending keys)
- **Phase 3:** Document Intelligence & Hybrid RAG (PyMuPDF, python-docx, chunking, embeddings, Supabase pgvector)
- **Phase 4:** Authentication & Persistent Storage (Supabase Auth, SQL migrations, RLS, profiles, sessions)
- **Phase 5:** Professional Frontend (Landing, Auth, Dashboard, Workspace, Library, History, Settings)
- **Phase 6:** Public Deployment Preparation (Vercel configs, CORS, env vars, serverless hardening)
- **Phase 7:** Final Validation & MVP Release

## Pending External Configuration

- `GEMINI_API_KEY` (required in `backend/.env` for live Phase 2 web research run)
- `TAVILY_API_KEY` (required in `backend/.env` for live Phase 2 web research run)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (required in Phase 3/4)
- Google OAuth Client ID/Secret configured in Supabase (optional in Phase 4)

## Technical Decisions

- **Dependency Injection via Protocols:** Agents accept `StructuredLLMProvider`, `WebSearchProvider`, and optional `DocumentRetrieverProvider` protocols so business logic stays decoupled from vendor SDKs and LangGraph routing is testable without live API calls.
- **Deterministic Reference Rendering:** Report Writer generates body sections only; the `## References` section is rendered deterministically from real retrieved `SourceItem` objects, and fabricated bracketed citation IDs are stripped automatically.
- **Honest Grounding Metrics:** `QualityMetrics` counts citations strictly inside the report body (never counting the References list itself) and explicitly notes it measures citation linkage rather than guaranteed factual accuracy.
- **Loop Prevention:** Conditional routing checks `attempt <= max_retries` and drops duplicate queries; graph invocations also set an explicit `recursion_limit`.

## Known Issues

- `backend/.env` has not been created yet, so live Gemini/Tavily execution returns HTTP `503` with a clear configuration message until keys are supplied.
- Document retrieval (`mode="document"` / `mode="combined"`) logs a clear warning until the Phase 3 RAG retriever is connected.

## Next Recommended Task

1. Add `GEMINI_API_KEY` and `TAVILY_API_KEY` to `backend/.env` to run a live Phase 2 web research verification test.
2. Begin **Phase 3 — Document Intelligence & Hybrid RAG** (PyMuPDF, `python-docx`, chunking, Gemini embeddings, Supabase pgvector schema & hybrid vector+FTS+RRF retrieval, wired into the existing `DocumentRetrieverProvider` hook).
