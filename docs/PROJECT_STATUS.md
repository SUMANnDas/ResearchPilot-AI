# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 5 — Professional Frontend** (Complete) → Ready for **Phase 6 — Public Deployment Preparation**

## Completed Features

- **Phase 1 — Project Initialization:** Monorepo, FastAPI core, Next.js 16.5.3 + Tailwind v4, docs.
- **Phase 2 — AI Research Engine:** Gemini & Tavily providers, LangGraph 5-agent `StateGraph`, conditional retry loop (max 2 retries), untrusted-source delimiters, citation validation/stripping, body-only grounding metrics, SSE streaming.
- **Phase 3 — Document Intelligence & Hybrid RAG:** PyMuPDF / `python-docx` / TXT extraction, configurable chunker (`800`/`100`), `gemini-embedding-001` (`768` dims + L2 normalization), pgvector + FTS migration (`001_initial_schema.sql`), RRF fusion (`k=60`), ingestion rollback cleanup, document endpoints.
- **Phase 4 — Authentication & Persistent Storage:** ReportLab PDF export, `@supabase/supabase-js` + `@supabase/ssr`, atomic `consume_research_quota` RPC (`002_atomic_usage_rpc.sql`), protected research/document/account endpoints, ownership checks (`403`), quota checks (`429`), follow-up Q&A.
- **Phase 5 — Professional Frontend:**
  - Added `react-markdown` + `remark-gfm` for XSS-safe Markdown rendering (`components/safe-markdown.tsx`) with interactive clickable `[W*]` / `[D*]` citation badges that highlight and scroll to the corresponding source card.
  - Auth session context (`components/auth-provider.tsx`) restoring sessions across refreshes, display-name/initials header helper (never exposing raw email as primary header username), and clean unconfigured-env notice.
  - Responsive authenticated SaaS shell (`components/app-shell.tsx`) with sticky desktop sidebar + mobile slide-over drawer.
  - Public Landing Page (`app/page.tsx`) with clear workflow explanation, 3 modes, and security/grounding transparency.
  - Auth Pages: `/login`, `/signup`, `/verify-email`, `/forgot-password`, `/reset-password` (Supabase Auth + Google OAuth, zero custom OTP).
  - Authenticated App Pages:
    - `/dashboard` (real daily usage meter, real session & doc counts, quick modes, recent lists)
    - `/research` (mode selector, up-to-5 document picker, live SSE progress timeline, safe Markdown report, clickable citations panel, honest grounding indicators, Copy Markdown, Export PDF, follow-up Q&A, saved `?session=<id>` loading)
    - `/documents` (PDF/DOCX/TXT upload ≤ 3 MB, search & status filter, delete confirmation modal)
    - `/history` (saved sessions, search & mode filter, open in workspace, delete confirmation modal)
    - `/settings` (display name edit wired to `PATCH /api/v1/profile`, real usage & limits, sign out)
  - Verification: `eslint` 0 errors / 0 warnings; `next build` compiled and prerendered all 13 routes cleanly.

## Planned Phases

- **Phase 1–5:** Done (automated verification complete; live cloud E2E test awaits env keys)
- **Phase 6:** Public Deployment Preparation (Vercel runtime hardening, lean requirements review, CORS/redirect docs, security headers, production checklist)
- **Phase 7:** Final Validation & MVP Release

## Pending External Configuration

- Backend `backend/.env`: `GEMINI_API_KEY`, `TAVILY_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`.
- Frontend `frontend/.env.local`: `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_SITE_URL`.
- Apply `supabase/migrations/001_initial_schema.sql` and `002_atomic_usage_rpc.sql` in Supabase SQL Editor.
- Create private Storage bucket `research-documents` and configure Auth Redirect URLs + optional Google OAuth.

## Next Recommended Task

Begin **Phase 6 — Public Deployment Preparation**: audit Vercel Python serverless compatibility, add security headers (`next.config.ts`), verify lean dependency packaging, write step-by-step Vercel + Supabase production deployment guide in `docs/DEPLOYMENT.md`, and run final backend + frontend checks.
