# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 6 — Public Deployment Preparation** (Complete) → Ready for **Phase 7 — Final Validation & MVP Release** (requires cloud credentials to run live E2E)

## Completed Features

- **Phase 1 — Project Initialization:** Monorepo, FastAPI core, Next.js 16.5.3 + Tailwind v4, docs.
- **Phase 2 — AI Research Engine:** Gemini & Tavily providers, LangGraph 5-agent `StateGraph`, conditional retry loop (max 2 retries), untrusted-source delimiters, citation ID validation/stripping, body-only grounding metrics, SSE streaming.
- **Phase 3 — Document Intelligence & Hybrid RAG:** PyMuPDF / `python-docx` / TXT extraction, configurable chunker (`800`/`100`), `gemini-embedding-001` (`768` dims + L2 normalization), pgvector + FTS migration (`001_initial_schema.sql`), RRF fusion (`k=60`), ingestion rollback cleanup, document endpoints.
- **Phase 4 — Authentication & Persistent Storage:** ReportLab PDF export, `@supabase/supabase-js` + `@supabase/ssr`, atomic `consume_research_quota` RPC (`002_atomic_usage_rpc.sql`), protected research/document/account endpoints, ownership checks (`403`), quota checks (`429`), follow-up Q&A.
- **Phase 5 — Professional Frontend:** Landing page, Supabase Auth flows (`/login`, `/signup`, `/verify-email`, `/forgot-password`, `/reset-password`, `/auth/callback`), responsive SaaS shell with mobile drawer, `/dashboard`, `/research`, `/documents`, `/history`, `/settings`, XSS-safe Markdown renderer with interactive `[W*]`/`[D*]` citation badges.
- **Phase 6 — Public Deployment Preparation:**
  - Split `pytest` into `backend/requirements-dev.txt` to keep Vercel Python production bundle lean (`backend/requirements.txt`).
  - Configured `maxDuration: 60` in `backend/vercel.json`.
  - Added HTTP security headers middleware in `backend/app/main.py` and security headers (`HSTS`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`) in `frontend/next.config.ts`.
  - Added `frontend/.env.local.example` listing only public `NEXT_PUBLIC_*` vars.
  - Completed secrets & serverless safety audit (0 secret refs in `frontend/`, 0 local disk/SQLite writes, only `.env.example` tracked).
  - Finalized step-by-step Supabase + dual-project Vercel guide and post-deployment smoke checklist in `docs/DEPLOYMENT.md`.
  - Verification: `20 passed` backend pytest; frontend `eslint` (0 errors/warnings) and `next build` (all 13 routes green).

## Pending External Configuration (Required for Phase 7 Live E2E & Release)

- Create Supabase project, run `001_initial_schema.sql` and `002_atomic_usage_rpc.sql`, create private `research-documents` bucket, configure Auth Redirect URLs (and optional Google OAuth).
- Set `backend/.env` / Vercel Backend Env Vars (`GEMINI_API_KEY`, `TAVILY_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `CORS_ORIGINS`).
- Set `frontend/.env.local` / Vercel Frontend Env Vars (`NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_SITE_URL`).

## Next Recommended Task

Push repository to GitHub, deploy Supabase + Vercel following `docs/DEPLOYMENT.md`, and complete the **Phase 7** live end-to-end validation checklist before sharing publicly.
