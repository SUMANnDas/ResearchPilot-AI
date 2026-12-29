# Project Status — ResearchPilot AI

Last Updated: 2026-12-29

## Live Production URLs

- **Frontend (Vercel):** https://researchpilot-ai-theta.vercel.app
- **Backend (Vercel Python):** https://researchpilot-ai-api.vercel.app
- **GitHub Repository:** https://github.com/SUMANnDas/ResearchPilot-AI (`main`)
- **Supabase Project:** `https://eqlmqzygogguejkneksj.supabase.co` (`researchpilot-ai`, `ap-south-1` Mumbai, Free plan)

## All 8 Deployment & Integration Phases

- **Phase 1 — GitHub Publication:** **Verified** (`main`, clean tree, zero secrets in git history, README rendered, About description saved).
- **Phase 2 — Backend Vercel (`researchpilot-ai-api`):** **Verified** (`production`, `/api/v1/health` `200 OK` with all 3 integration flags `true`, `/docs` `404`, all 5 protected endpoints `401`, invalid JWT `401`, security headers active).
- **Phase 3 — Frontend Vercel (`researchpilot-ai`):** **Verified** (all 11 UI routes `200 OK`, all 5 security headers active, exact `CORS_ORIGINS` = `https://researchpilot-ai-theta.vercel.app` allowing prod frontend `200` and blocking `https://evil.example` `400`).
- **Phase 4 — Supabase Production Auth URLs:** **Verified** (`Site URL` = `https://researchpilot-ai-theta.vercel.app`, Redirect URLs keep `http://localhost:3000/auth/callback` and add `https://researchpilot-ai-theta.vercel.app/auth/callback`).
- **Phase 5 — Google OAuth:** **Verified** (`/auth/v1/authorize?provider=google` returns `302` → `https://accounts.google.com/...`, exact callback `https://eqlmqzygogguejkneksj.supabase.co/auth/v1/callback`, minimal scopes `email profile`).
- **Phase 6 — Google Sign-In UI Polish:** **Verified** (branded `GoogleAuthButton`, loading state, cancellation/error banner on `/login` & `/signup`).
- **Phase 7 — Live Production E2E Suite (11/11 PASSED on `https://researchpilot-ai-api.vercel.app`):**
  1. `GET /api/v1/profile` → `200` (`display_name` auto-created by `handle_new_user`)
  2. `GET /api/v1/usage` → `200` (`0 / 3`)
  3. `POST /api/v1/documents/upload` → `201` in **`6.87s`** (`status: ready`, `pages: 2`, `chunks: 2`)
  4. Private Storage unauthenticated public GET → **`400`** (blocked)
  5. Cross-user document ownership check → **`403`** (blocked)
  6. `POST /api/v1/research/run` (`mode="combined"`) → **`200`** in **`25.57s`** (`13` sources: `11` web + `2` doc, **`12/13` cited = `92%`**, `0` unsupported claims, `0` contradictions)
  7. `POST /api/v1/research/sessions/{id}/export-pdf` → **`200`**, **`7,839` bytes**, valid `%PDF-`
  8. `GET /api/v1/sessions` (u1) → **`200`** (`count: 1`)
  9. Cross-user session isolation check (u2) → **`404`** (isolated)
  10. `GET /api/v1/usage` after run → **`1 / 3`**
  11. 4th request daily quota check → **`429`** (`Daily research limit reached (3 requests/day). Please try again tomorrow.`)
  - Temp storage file and both temp test users cleaned up automatically.
- **Phase 8 — Documentation & GitHub Sync:** **Complete**.

## Remaining Human Interactive Checks

- Sign in once in a browser using **Continue with Google** (remember: while Google Cloud OAuth is in **Testing** mode, only accounts added under **Test users** can sign in; publish the OAuth app in Google Cloud Console when ready for public Google sign-ins).
- Spot-check the mobile navigation drawer on a phone or DevTools mobile viewport (`390px`).

## Minor Maintenance Notes (Non-blocking)

- Pin Python `3.12` in `backend/.python-version` to silence Vercel's future default Python version notice.
- Vercel notes `builds` in `backend/vercel.json` overrides dashboard build settings (works cleanly as deployed).
- Post-v1.0 backlog: cross-encoder reranking, report comparison, academic paper connectors, multi-model support, RAGAS evaluation, LangSmith tracing, document retry button, collaborative workspaces, multilingual support.
