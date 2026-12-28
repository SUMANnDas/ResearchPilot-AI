# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Live Cloud Integration — Step 1 of 6: Supabase Configuration** (DB, Storage, RLS, Grants, Auth URLs & Live Backend Connectivity **Verified**; interactive browser signup/email verification test awaits user-approved test email)

1. **Supabase** (project, migrations `001`–`003`, private Storage bucket, Auth redirects, local env, live DB/RPC/Storage/RLS/JWT tests) — **Verified**
2. **Gemini API** integration — Next
3. **Tavily API** integration — Pending
4. **Live end-to-end research validation** (real sources, citations, execution timings vs timeout) — Pending
5. **GitHub preparation** — Pending
6. **Vercel deployment** — Pending

## Live Supabase Verification Summary (2026-12-28)

- **Project:** `researchpilot-ai` (Organization: `ResearchPilot`, Region: `ap-south-1` Mumbai, Plan: `FREE`)
- **Project URL:** `https://eqlmqzygogguejkneksj.supabase.co`
- **Migrations applied cleanly:**
  - `supabase/migrations/001_initial_schema.sql`
  - `supabase/migrations/002_atomic_usage_rpc.sql`
  - `supabase/migrations/003_api_grants.sql` *(added after live test caught hardened default public-schema ACLs on new Supabase projects)*
- **Schema verified (22/22 checks):**
  - Extensions: `vector` (`0.8.2`), `pgcrypto` (`1.3`)
  - Embedding dimension: `document_chunks.embedding` = `vector(768)`
  - All 7 tables exist with `RLS_ON` (`profiles`, `research_sessions`, `documents`, `document_chunks`, `research_reports`, `research_messages`, `usage_tracking`)
  - All 5 functions/RPCs exist (`handle_new_user`, `set_updated_at`, `match_document_chunks`, `search_document_chunks_fts`, `consume_research_quota`)
  - All 7 indexes exist (including HNSW cosine and GIN FTS)
- **Storage:** Private bucket `research-documents` (`public: False`, 5 MB limit, 0 public policies). Live probe uploaded, confirmed unauthenticated public GET returned `400`, and cleaned up the probe object.
- **Auth settings:** `Site URL` = `http://localhost:3000`, Redirect URL = `http://localhost:3000/auth/callback`, Email provider & `Confirm email` enabled, Google OAuth disabled for now.
- **API Keys compatibility:** Confirmed Supabase's new **Publishable / Secret** key pair works end-to-end with `supabase-py` `2.34.3` and FastAPI JWT verification.
- **Least-privilege checks:**
  - `anon`/publishable key blocked from `documents` (`42501`) and `consume_research_quota` (`42501`).
  - Live FastAPI `/api/v1/health` → `200 OK` (`supabase: true`, `gemini: false`, `tavily: false`).
  - Live FastAPI `/api/v1/profile` without token → `401`; with invalid Bearer JWT → `401`.
- **DX fix:** Updated `backend/app/core/config.py` to resolve `backend/.env` relative to the backend directory rather than cwd.
- **Automated tests:** Backend `pytest -v`: **20 passed** (zero warnings).

## Remaining Supabase Check

- Interactive browser **signup → email verification → `/auth/callback` → `/dashboard` → refresh persistence** test requires a user-approved test email address (no passwords or OTPs requested in chat).

## Post-v1.0 Backlog

- Cross-encoder reranking, report comparison, academic paper connectors, multi-model support, RAGAS evaluation, LangSmith observability, document retry endpoint, collaborative workspaces, multilingual research.
