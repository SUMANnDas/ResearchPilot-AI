# AGENTS.md — ResearchPilot AI

Guide for coding agents (Antigravity, Codex, and human contributors) working in this repository.

## Project Purpose

**ResearchPilot AI** (*Intelligent Research. Reliable Evidence.*) is a public, Vercel-deployable agentic research and document intelligence platform. It uses a genuine stateful **LangGraph** multi-agent workflow, hybrid RAG over **Supabase pgvector**, and **Tavily** web search to produce citation-backed research reports.

## Approved Technology Stack

- **Frontend:** Next.js (App Router), TypeScript (strict), Tailwind CSS, Lucide icons, Recharts (only where genuinely useful).
- **Backend:** Python 3.12, FastAPI, Pydantic v2, LangChain, LangGraph, Uvicorn (local dev).
- **AI / Search:** Google Gemini API, Gemini Embedding API, Tavily Search API.
- **Database / Auth / Storage:** Supabase PostgreSQL, pgvector, Supabase Auth, Supabase Storage.
- **Documents:** PyMuPDF (`fitz`), `python-docx`, ReportLab (PDF export).
- **Deployment:** Vercel (separate frontend and backend projects from the same GitHub repo).

Do **not** introduce Docker, Kubernetes, Redis, Celery, or SQLite/local file persistence for production state.

## Architecture Boundaries

- Keep `frontend/` and `backend/` independently deployable.
- Backend layering:
  - `app/api/` — Thin HTTP route handlers, request/response validation, auth dependencies.
  - `app/core/` — Settings, logging, exceptions.
  - `app/providers/` — Isolated LLM, embedding, and Tavily clients.
  - `app/agents/` — Specialized LangGraph node functions (Planner, Retrieval, Analyst, Evidence Verifier, Report Writer).
  - `app/graphs/` — Typed state schema, conditional routing, compiled `StateGraph`.
  - `app/rag/` — Extraction, chunking, indexing, hybrid retrieval (vector + FTS + RRF).
  - `app/repositories/` — Supabase database/storage queries only.
  - `app/services/` — Business logic orchestrating repos, graphs, and quotas.
  - `app/security/` — JWT verification, ownership guards, rate limiting, prompt-injection defenses.
  - `app/schemas/` — Shared Pydantic request/response and structured LLM output models.
  - `app/prompts/` — Versioned prompt templates separated from agent logic.
- Frontend layering:
  - `src/app/` (or `app/`) — Next.js App Router pages/layouts.
  - `components/` — Reusable UI primitives and layout shells.
  - `features/` — Feature-specific modules (research workspace, documents, history, settings).
  - `services/` — Typed API client wrappers.
  - `lib/` — Supabase browser/server helpers and formatting utilities.
  - `types/` — Strict shared TypeScript interfaces.

## Coding Conventions

- Never create fake data, mock production AI outputs, or non-functional UI controls.
- Deterministic fixtures are allowed **only** inside automated tests, clearly marked as tests.
- Avoid deprecated LangChain APIs; verify current SDK signatures when integrating.
- Full type annotations in Python; strict TypeScript (`noImplicitAny`, strict mode).
- Separate business logic from API routes and LLM providers from agent logic.
- No empty placeholder modules solely to mirror a directory tree.

## Authentication Rules

- Use Supabase Authentication exclusively (email/password, email verification, Google OAuth, password reset).
- **Do not** build a redundant custom OTP layer on top of Supabase Auth.
- Restore/persist authenticated sessions across refreshes and after signup verification without redirect loops.
- Prefer display name / initials in the header; never overwrite uploaded document metadata with account profile data.

## Security Rules

- Never expose `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, or `TAVILY_API_KEY` to the frontend, git history, or logs.
- Every protected FastAPI endpoint must independently verify the Supabase JWT and resource ownership.
- Enforce RLS on all Supabase user tables.
- Treat uploaded documents and web results as **untrusted data** — defend against prompt injection.
- Enforce server-side defaults: 3 research requests/user/day, 3 MB direct upload limit, 5 docs/session, max 2 retrieval retries, bounded timeouts.
- Sanitize error messages returned to clients; never expose hidden chain-of-thought.

## Deployment Restrictions

- Serverless-safe: no reliance on local disk, SQLite, or in-memory state across requests.
- Keep Python dependencies lean for Vercel Python runtime compatibility.
- Configure `CORS_ORIGINS` and Supabase redirect URLs for production domains.

## Testing & Verification Commands

- Backend smoke tests: `cd backend && .\.venv\Scripts\python -m pytest`
- Backend dev server: `cd backend && .\.venv\Scripts\uvicorn app.main:app --reload --port 8000`
- Frontend typecheck & build: `cd frontend && npm run build`
- Frontend lint: `cd frontend && npm run lint`
- Frontend dev server: `cd frontend && npm run dev`

## Git Workflow

- Commit after each stable milestone with descriptive messages.
- Check `docs/PROJECT_STATUS.md` and `git log` before editing to preserve previous agents' completed work.
- Never commit `.env`, virtual environments, `node_modules`, or build outputs.
