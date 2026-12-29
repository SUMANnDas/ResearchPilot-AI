# Project Status — ResearchPilot AI

Last Updated: 2026-12-29

## Current Phase

**Full Local + Live Cloud Integration Verified** → Ready for **GitHub Push & Vercel Production Deployment**

1. **Supabase** (`researchpilot-ai`, migrations `001`–`003`, private Storage bucket, Auth redirects, RLS/grants, live DB/RPC/Storage/Auth tests) — **Verified**
2. **Gemini API** (`gemini-3.5-flash-lite` structured output + `gemini-embedding-001` 768-dim L2-normalized embeddings + transient `503`/`429` retry) — **Verified**
3. **Tavily API** (live web search returning real URLs & snippets) — **Verified**
4. **Live End-to-End Research & RAG Validation** (5-agent LangGraph Web Research, ReportLab PDF export, real PDF upload → pgvector → hybrid vector+FTS+RRF retrieval, cross-user isolation, atomic `3/day` quota) — **Verified**
5. **GitHub Preparation** — Ready (awaiting user's GitHub remote URL)
6. **Vercel Deployment** — Ready (follow `docs/DEPLOYMENT.md`)

## Live Integration Verification Summary (2026-12-29)

- **Backend `/api/v1/health`:** `200 OK` — `{'gemini': True, 'tavily': True, 'supabase': True}`
- **Gemini Chat (`gemini-3.5-flash-lite`):** Switched from `gemini-2.5-flash` (deprecated for new API keys) and removed ignored `temperature` param. Structured output ping: `3.00s` (`ok=True`). Added bounded retry/backoff on transient `503`/`UNAVAILABLE`/`429`.
- **Gemini Embeddings (`gemini-embedding-001`):** `1.16s` → `len=768`, `l2_norm=1.000000`.
- **Tavily Web Search:** `1.33s` → 3 real web sources with rich snippets.
- **Live 5-Agent LangGraph Web Research Run:**
  - Total: **`41.95s`** (including automatic recovery from two transient Gemini `503` spikes; ~`25s` nominal — fits inside both `RESEARCH_TIMEOUT_SECONDS=120` and Vercel `maxDuration=60`).
  - Per-node timings: `planner` `4.16s`, `retrieval` `2.44s` (12 unique real web sources), `analyst` `23.23s` (with retries), `verifier` `2.52s` (8 supported, 0 unsupported), `writer` `9.60s`.
  - Grounding: **10 / 12 sources cited (`83%` coverage), `0` invalid citations**.
  - PDF export: **`8,078 bytes`**, valid `%PDF-`.
- **Live Supabase Document RAG & Quota Round-Trip (auto-cleaned temp user/doc/storage):**
  - `handle_new_user` trigger auto-created `profiles` row (`display_name` preserved).
  - Real 2-page PDF ingestion: `2.77s` → `status=ready`, `pages=2`, `chunks=2`.
  - Hybrid Vector + FTS + RRF retrieval: `3.97s` → correctly ranked Page 2 first for the limits query.
  - Cross-user isolation: **`0` hits** returned to another `user_id`.
  - Atomic quota RPC `[1..4]`: `(True, 1, 2)`, `(True, 2, 1)`, `(True, 3, 0)`, **`(False, 3, 0)`**.
  - Temp document, Storage object, and test user deleted cleanly.
- **Automated Tests:**
  - Backend `pytest -v`: **20 passed** (updated `test_research_api_unconfigured_returns_503` to use `_env_file=None` so tests stay deterministic when `backend/.env` is populated).
  - Frontend `npm run lint`: **0 errors, 0 warnings**.
  - Frontend `npm run build`: **13 routes green** (from Phase 6/7).

## Remaining Manual Step to Go Public

1. Create an empty GitHub repository, add remote & push (`git remote add origin <url> && git push -u origin master`).
2. Follow `docs/DEPLOYMENT.md` to create the two Vercel projects (`backend/` and `frontend/`) and add the production environment variables + Supabase production Redirect URL (`https://<your-frontend-domain>/auth/callback`).
3. Run one quick browser walkthrough on the live deployed URL (signup → email verification link → `/dashboard` → refresh persistence → web/document research → mobile drawer check).
