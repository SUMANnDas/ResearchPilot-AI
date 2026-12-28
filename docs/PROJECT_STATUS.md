# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Live Cloud Integration — Step 1 of 6: Supabase Configuration** (In Progress)

All 7 implementation phases and local automated validation are complete (`921c767`). Now proceeding incrementally through live cloud integration before Vercel deployment:

1. **Supabase** (DB migrations, private Storage bucket, Auth redirects, env vars) — **In Progress**
2. **Gemini API** integration — Pending
3. **Tavily API** integration — Pending
4. **Live end-to-end research validation** (real sources, citations, execution timings vs timeout) — Pending
5. **GitHub preparation** — Pending
6. **Vercel deployment** — Pending

## Completed Phases (All 7 Implemented)

- **Phase 1 — Project Initialization:** Monorepo, FastAPI core, Next.js 16.5.3 + Tailwind v4, docs.
- **Phase 2 — AI Research Engine:** Gemini & Tavily providers, LangGraph 5-agent `StateGraph`, conditional retry loop (max 2 retries), untrusted-source delimiters, citation validation/stripping, body-only grounding metrics, SSE streaming.
- **Phase 3 — Document Intelligence & Hybrid RAG:** PyMuPDF (`import pymupdf`, deprecation-free) / `python-docx` / TXT extraction, configurable chunker (`800`/`100`), `gemini-embedding-001` (`768` dims + L2 normalization), pgvector + FTS migration (`001_initial_schema.sql`), RRF fusion (`k=60`), ingestion rollback cleanup, document endpoints.
- **Phase 4 — Authentication & Persistent Storage:** ReportLab PDF export, `@supabase/supabase-js` + `@supabase/ssr`, atomic `consume_research_quota` RPC (`002_atomic_usage_rpc.sql`), protected research/document/account endpoints, ownership checks (`403`), quota checks (`429`), follow-up Q&A.
- **Phase 5 — Professional Frontend:** Landing page, Supabase Auth flows (`/login`, `/signup`, `/verify-email`, `/forgot-password`, `/reset-password`, `/auth/callback`), responsive SaaS shell with mobile drawer, `/dashboard`, `/research`, `/documents`, `/history`, `/settings`, XSS-safe Markdown renderer with interactive `[W*]`/`[D*]` citation badges.
- **Phase 6 — Public Deployment Preparation:** Lean `backend/requirements.txt` (dev `pytest` split to `requirements-dev.txt`), `maxDuration: 60` in `backend/vercel.json`, HTTP security headers in both FastAPI & Next.js, `frontend/.env.local.example`, finalized `docs/DEPLOYMENT.md`.
- **Phase 7 — Local Validation Complete:**
  - Replaced deprecated `import fitz` with `import pymupdf` in `backend/app/rag/extraction.py` and `backend/tests/test_rag_pipeline.py`.
  - Backend pytest: **20 passed** (zero warnings).
  - Live Uvicorn probe: `GET /api/v1/health` `200 OK`, security headers verified, all 5 protected endpoints return `401` unauthenticated, CORS allows `http://localhost:3000` (`200`) and blocks `https://evil.example` (`400`).
  - Live Next.js production server probe: all 11 UI routes return `200 OK` with all 5 security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`, `HSTS`, `Permissions-Policy`).
  - Frontend ESLint (`0` errors/warnings) & production build (`13` routes) verified.
  - Secrets & serverless safety audit passed (`0` backend secrets in `frontend/`, `0` local disk/SQLite writes).

## Pending Cloud-Only Validation (Requires Live Credentials)

Live tests below cannot execute until `backend/.env`, `frontend/.env.local`, and Supabase migrations are configured (or deployed to Vercel following `docs/DEPLOYMENT.md`):

- [ ] Real Supabase signup → email verification → `/dashboard` redirect & session persistence across refresh
- [ ] Optional Google OAuth login and header display name/initials rendering
- [ ] Live Web Research run (`GEMINI_API_KEY` + `TAVILY_API_KEY`) with `W1..Wn` citations & History persistence
- [ ] Live PDF upload (≤ 3 MB) → pgvector embedding indexing → Document & Combined research citing `D1` with page numbers
- [ ] Live ReportLab PDF download from a persisted session
- [ ] Live 4th daily research request returning HTTP `429`
- [ ] Visual check on physical/emulated mobile viewport after deployment

## Backlog (Post-v1.0 MVP)

- Cross-encoder reranking
- Research report comparison
- Academic paper retrieval connectors
- Multi-model support
- RAGAS evaluation suite & LangSmith observability
- Document retry endpoint for failed uploads
- Collaborative workspaces & multilingual research
