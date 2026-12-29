# Project Status — ResearchPilot AI

Last Updated: 2026-12-29

## Live Production Deployment

- **Frontend (Vercel):** https://researchpilot-ai-theta.vercel.app
- **Backend (Vercel Python):** https://researchpilot-ai-api.vercel.app
- **GitHub Repository:** https://github.com/SUMANnDas/ResearchPilot-AI (`main`)
- **Supabase Project:** `https://eqlmqzygogguejkneksj.supabase.co` (`researchpilot-ai`, `ap-south-1` Mumbai, Free plan)

## Phase Completion Status

- **Phase 1 — GitHub Publication:** **Verified** (`main` pushed, README rendered, About description saved, zero secret files tracked).
- **Phase 2 — Backend Vercel Deployment (`researchpilot-ai-api`):** **Verified** (`27s` build, `200 OK` on `/api/v1/health`, `environment: "production"`, `gemini: true`, `tavily: true`, `supabase: true`, `/docs` → `404`, all 5 protected endpoints → `401`, invalid JWT → `401`, security headers active).
- **Phase 3 — Frontend Vercel Deployment (`researchpilot-ai`):** **Verified** (all 11 routes return `200 OK`, all 5 security headers active, `NEXT_PUBLIC_SITE_URL` set as `Config` to exact assigned origin `https://researchpilot-ai-theta.vercel.app`, backend `CORS_ORIGINS` updated to exact origin only & redeployed — `200` allowed for prod frontend, `400` blocked for `https://evil.example`).
- **Phase 4 — Supabase Production Auth URLs:** **Action Needed** (browser permission timed out opening `supabase.com`; set `Site URL` to `https://researchpilot-ai-theta.vercel.app` and add `https://researchpilot-ai-theta.vercel.app/auth/callback` while keeping `http://localhost:3000/auth/callback`).
- **Phase 5 — Google OAuth Configuration:** **Action Needed** (follow Section 2 of `docs/DEPLOYMENT.md` in Google Cloud Console & Supabase → Providers → Google using callback `https://eqlmqzygogguejkneksj.supabase.co/auth/v1/callback`).
- **Phase 6 — Google Sign-In UI Polish:** **Complete** (branded `GoogleAuthButton` with official multicolor Google mark, loading spinner, cancellation/error handling on `/login` & `/signup`, verified `eslint` 0 errors and `next build` 13 routes green).
- **Phase 7 — Live Production E2E Walkthrough:** Pending completion of Phases 4 & 5 + user check of `GEMINI_API_KEY` paste in Vercel (`researchpilot-ai-api`).
- **Phase 8 — Documentation & GitHub Sync:** **Complete** (README, `DEPLOYMENT.md`, and `PROJECT_STATUS.md` updated with live URLs and Google OAuth instructions).

## Verified Live Integrations (from prior local cloud run)

- **Gemini (`gemini-3.5-flash-lite` + `gemini-embedding-001`):** chat `3.00s`, 768-dim L2-normalized embedding `1.16s`, transient `503`/`429` retry/backoff verified live.
- **Tavily Search:** `1.33s` returning real URLs & snippets.
- **5-Agent LangGraph Web Research:** `41.95s` total (with two `503` retries; ~`25s` nominal), 12 unique sources, 10/12 cited (`83%`), `0` invalid citations, valid `8,078`-byte ReportLab PDF.
- **Supabase RAG & Atomic Quota:** `handle_new_user` trigger verified, 2-page PDF ingested in `2.77s`, hybrid Vector+FTS+RRF search `3.97s`, cross-user isolation `0` hits, atomic quota `[1..4]` → `(True,1,2), (True,2,1), (True,3,0), (False,3,0)`.

## Known Caveats & Next Steps

1. Double-check `GEMINI_API_KEY` in Vercel → `researchpilot-ai-api` → Settings → Environment Variables (first character may have been dropped during paste).
2. Complete Supabase Redirect URLs (Phase 4) and Google Cloud OAuth setup (Phase 5).
3. Run final signed-in production tests (Email signup/verify/refresh, Google Sign-In, live Web + Document + Combined research, PDF export, `429` quota limit, and mobile drawer check).
4. Optional maintenance: pin Python `3.12` via `backend/.python-version` to silence Vercel's future-default warning.
