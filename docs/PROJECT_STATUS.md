# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 1 — Project Initialization** (Completed) → Ready for **Phase 2 — AI Research Engine**

## Completed Features

- Monorepo initialized with Git, `.gitignore`, `.env.example`, `README.md`, `AGENTS.md`, and `docs/` (`ARCHITECTURE.md`, `DEVELOPMENT.md`, `DEPLOYMENT.md`, `PROJECT_STATUS.md`).
- **Backend (`backend/`):** Python 3.12 virtual environment (`backend/.venv`), FastAPI app (`app/main.py`), centralized Pydantic Settings (`app/core/config.py`), CORS middleware, sanitized unhandled exception handler, `vercel.json`, `GET /`, `GET /api/v1/health`, and pytest smoke tests (`tests/test_health.py`).
- **Frontend (`frontend/`):** Next.js 16.5.3 (App Router, TypeScript strict, Tailwind CSS v4, Turbopack), `lucide-react`, clean Phase 1 landing shell using Geist font and ResearchPilot AI design tokens.

## In-Progress Features

- None (awaiting start of Phase 2).

## Planned Phases

- **Phase 1:** Project Initialization (done)
- **Phase 2:** AI Research Engine (Gemini, Tavily, 5-agent LangGraph workflow, web research)
- **Phase 3:** Document Intelligence & Hybrid RAG (PyMuPDF, python-docx, chunking, embeddings, Supabase pgvector)
- **Phase 4:** Authentication & Persistent Storage (Supabase Auth, SQL migrations, RLS, profiles, sessions)
- **Phase 5:** Professional Frontend (Landing, Auth, Dashboard, Workspace, Library, History, Settings)
- **Phase 6:** Public Deployment Preparation (Vercel configs, CORS, env vars, serverless hardening)
- **Phase 7:** Final Validation & MVP Release

## Pending External Configuration

- `GEMINI_API_KEY` (required in Phase 2 for live LLM calls)
- `TAVILY_API_KEY` (required in Phase 2 for live web search)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (required in Phase 3/4)
- Google OAuth Client ID/Secret configured in Supabase (optional in Phase 4)

## Technical Decisions

- **Monorepo Layout:** `frontend/` and `backend/` as independently deployable Vercel projects from the same GitHub repository.
- **Versions:** Python 3.12.4 (`fastapi` 0.169.1, `pydantic` 2.14.4, `uvicorn` 0.58.0, `pytest` 8.4.2); Node v26.13.0 / npm 11.20.0 (`next` 16.5.3, `react` 19.3.1, `tailwindcss` 4.3.3, `lucide-react`).
- **Vector Model Config:** Configurable via `GEMINI_EMBEDDING_MODEL` and `GEMINI_EMBEDDING_DIMENSIONS` (default `text-embedding-004` / 768 dims — will verify current Gemini embedding model availability in Phase 3).
- **No Extra Infrastructure:** No Docker, Redis, Celery, or Kubernetes for the MVP.

## Known Issues

- `next build` fetches Geist fonts from Google Fonts; offline/sandboxed builds require network access (or `next/font/local` if offline builds are needed).
- `fastapi.testclient` logs a benign deprecation notice suggesting `httpx2` instead of `httpx` in tests; harmless for runtime.
- `eslint-config-next@16.5.3` shows peer dependency warnings against `eslint@10` during `npm install`, though `npm run lint` passes cleanly.

## Next Recommended Task

Begin **Phase 2 — AI Research Engine**: implement Gemini & Tavily providers, LangGraph typed research state, 5 specialized agent nodes (`Planner`, `Retrieval`, `Analyst`, `Evidence Verifier`, `Report Writer`), conditional retry routing, source attribution (`W1..Wn`), structured report generation, API endpoint, and automated unit tests (plus live verification once `GEMINI_API_KEY` and `TAVILY_API_KEY` are supplied).
