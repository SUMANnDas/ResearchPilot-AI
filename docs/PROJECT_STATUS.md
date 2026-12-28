# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 4 — Authentication & Persistent Storage** (Code & Automated Tests Complete) → Ready for **Phase 5 — Professional Frontend**

## Completed Features

- **Phase 1 — Project Initialization:** Monorepo, FastAPI core, Next.js 16.5.3 + Tailwind v4, docs.
- **Phase 2 — AI Research Engine:** Gemini & Tavily providers, LangGraph 5-agent `StateGraph`, conditional retry loop (max 2 retries), untrusted-source delimiters, citation ID validation/stripping, body-only grounding metrics, SSE progress streaming.
- **Phase 3 — Document Intelligence & Hybrid RAG:** PyMuPDF / `python-docx` / TXT extraction, configurable chunker (`800`/`100`), `gemini-embedding-001` (`768` dims + L2 normalization), pgvector + FTS migration (`001_initial_schema.sql`), RRF fusion (`k=60`), ingestion rollback cleanup, document endpoints.
- **Phase 4 — Authentication & Persistent Storage:**
  - Added `reportlab` 4.5.1 (backend) and `@supabase/supabase-js` + `@supabase/ssr` (frontend).
  - SQL migration `supabase/migrations/002_atomic_usage_rpc.sql`: atomic `consume_research_quota` RPC preventing race-condition quota bypass.
  - Extended `SupabaseRepository` with profiles, usage tracking, atomic quota consumption, research sessions, reports, messages, and `verify_document_ownership`.
  - PDF report generator (`backend/app/services/pdf_export.py`) producing formatted ReportLab PDFs with verified references and transparent grounding metrics.
  - Protected `POST /api/v1/research/run` & `/stream` with independent Supabase JWT verification (`401`), document ownership check (`403`), atomic daily quota enforcement (`429`), and automatic persistence of sessions/reports/messages.
  - Added `POST /api/v1/research/sessions/{session_id}/export-pdf` and `POST /api/v1/research/sessions/{session_id}/follow-up`.
  - Added account endpoints (`backend/app/api/account.py`): `GET`/`PATCH /api/v1/profile`, `GET /api/v1/usage`, `GET /api/v1/sessions`, `GET /api/v1/sessions/{id}`, `DELETE /api/v1/sessions/{id}`.
  - Frontend auth & API foundation: `frontend/lib/supabase/client.ts`, `frontend/lib/supabase/server.ts`, `frontend/app/auth/callback/route.ts` (email verification & Google OAuth PKCE code exchange → `/dashboard`), `frontend/lib/user-display.ts` (display name/initials helper), `frontend/types/api.ts`, and `frontend/services/api.ts` (typed REST + SSE client).
  - Tests: `20 passed` backend pytest + clean frontend `eslint` and `next build`.

## Planned Phases

- **Phase 1–4:** Done (code & automated tests complete; live cloud tests await credentials)
- **Phase 5:** Professional Frontend (Landing, Login/Signup/Verify/Reset, Authenticated App Shell, Dashboard, Research Workspace, Document Library, Research History, Settings)
- **Phase 6:** Public Deployment Preparation (Vercel configs, CORS, env vars, serverless hardening)
- **Phase 7:** Final Validation & MVP Release

## Pending External Configuration

- Backend `backend/.env`: `GEMINI_API_KEY`, `TAVILY_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`.
- Frontend `frontend/.env.local`: `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_SITE_URL`.
- Run both migrations in Supabase SQL Editor: `001_initial_schema.sql` then `002_atomic_usage_rpc.sql`.
- Create private Storage bucket `research-documents`.
- Configure Google OAuth & Redirect URLs (`http://localhost:3000/auth/callback` and production URL) in Supabase Auth settings.

## Next Recommended Task

Begin **Phase 5 — Professional Frontend**: build the polished SaaS landing page, Supabase Auth pages (login, signup, email verification notice, password recovery), responsive authenticated sidebar shell (mobile drawer, safe initials/display name header), Dashboard, Research Workspace (mode selector, document picker, live SSE progress, safe Markdown renderer, citation panel, follow-up Q&A, copy & PDF export), Document Library, Research History, and Settings.
