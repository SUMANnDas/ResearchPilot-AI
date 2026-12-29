# Deployment Guide — ResearchPilot AI (Vercel + Supabase + Google OAuth)

## Live Production URLs

- **Frontend (Vercel):** `https://researchpilot-ai-theta.vercel.app`
- **Backend (Vercel Python):** `https://researchpilot-ai-api.vercel.app`
- **GitHub Repository:** `https://github.com/SUMANnDas/ResearchPilot-AI` (`main`)
- **Supabase Project URL:** `https://eqlmqzygogguejkneksj.supabase.co` (`ap-south-1` Mumbai)

ResearchPilot AI deploys as **two separate Vercel projects** from the same GitHub repository, backed by a single **Supabase** project.

---

## 1. Supabase Setup

1. Create a Supabase project (ensure PostgreSQL `vector` extension is available).
2. Open **SQL Editor** and run migrations in order:
   - [001_initial_schema.sql](../supabase/migrations/001_initial_schema.sql)
   - [002_atomic_usage_rpc.sql](../supabase/migrations/002_atomic_usage_rpc.sql)
   - [003_api_grants.sql](../supabase/migrations/003_api_grants.sql) *(explicit least-privilege grants required on newer Supabase projects with hardened default `public` schema ACLs)*
3. Open **Storage** and create a **private** bucket named `research-documents`.
4. Open **Authentication → URL Configuration**:
   - **Site URL:** `https://researchpilot-ai-theta.vercel.app`
   - **Redirect URLs:** add both exact paths:
     - `http://localhost:3000/auth/callback`
     - `https://researchpilot-ai-theta.vercel.app/auth/callback`

---

## 2. Google OAuth Setup (via Supabase Auth)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and select/create a project named **`ResearchPilot AI`**.
2. Open **Google Auth Platform → Branding / OAuth consent screen**:
   - **App name:** `ResearchPilot AI`
   - **User type:** `External`
   - **Homepage:** `https://researchpilot-ai-theta.vercel.app`
   - **Scopes:** basic identity scopes only (`openid`, `email`, `profile`).
   - *(While in Testing mode, add your test Google account(s) under **Test users**.)*
3. Open **Google Auth Platform → Clients → Create Client**:
   - **Application type:** `Web application`
   - **Name:** `ResearchPilot AI Web Client`
   - **Authorized JavaScript origins:**
     - `http://localhost:3000`
     - `https://researchpilot-ai-theta.vercel.app`
   - **Authorized redirect URI** *(exact Supabase callback — NOT `/auth/callback`)*:
     - `https://eqlmqzygogguejkneksj.supabase.co/auth/v1/callback`
4. Copy the generated **Client ID** and **Client Secret** directly into **Supabase → Authentication → Providers → Google**, toggle **Enable Sign in with Google**, and click **Save**. *(Never commit or share the Client Secret.)*

---

## 3. Backend Vercel Project (`researchpilot-ai-api`)

- **Root Directory:** `backend`
- **Preset:** FastAPI (`backend/vercel.json`, `maxDuration: 60`)
- **Environment Variables** (`Production and Preview`):

| Variable | Value / Notes |
|---|---|
| `APP_ENV` | `production` |
| `CORS_ORIGINS` | `https://researchpilot-ai-theta.vercel.app` *(exact origin — no wildcard)* |
| `GEMINI_API_KEY` | Google AI Studio API key (**secret**) |
| `GEMINI_CHAT_MODEL` | `gemini-3.5-flash-lite` |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` |
| `GEMINI_EMBEDDING_DIMENSIONS` | `768` |
| `TAVILY_API_KEY` | Tavily Search API key (**secret**) |
| `SUPABASE_URL` | `https://eqlmqzygogguejkneksj.supabase.co` |
| `SUPABASE_ANON_KEY` | Supabase `default` Publishable key |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase `default` Secret key (**secret — backend only**) |
| `SUPABASE_STORAGE_BUCKET` | `research-documents` |
| `MAX_RESEARCH_REQUESTS_PER_DAY` | `3` |
| `MAX_UPLOAD_SIZE_MB` | `3` |
| `MAX_DOCUMENTS_PER_SESSION` | `5` |
| `MAX_RETRIEVAL_RETRIES` | `2` |
| `RESEARCH_TIMEOUT_SECONDS` | `55` |
| `LLM_TIMEOUT_SECONDS` | `30` |

---

## 4. Frontend Vercel Project (`researchpilot-ai`)

- **Root Directory:** `frontend`
- **Preset:** Next.js
- **Environment Variables** (public only — `Config`, never `Secret`):

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://researchpilot-ai-api.vercel.app` |
| `NEXT_PUBLIC_SUPABASE_URL` | `https://eqlmqzygogguejkneksj.supabase.co` |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase `default` Publishable key |
| `NEXT_PUBLIC_SITE_URL` | `https://researchpilot-ai-theta.vercel.app` |

---

## 5. Production Notes

- **No local disk persistence:** File extraction (`PyMuPDF`, `python-docx`) and PDF export (`ReportLab`) run strictly in memory (`io.BytesIO`); files and vectors live in Supabase.
- **Lean production dependencies:** `pytest` is isolated in `backend/requirements-dev.txt`.
- **API Docs disabled in production:** FastAPI Swagger `/docs` returns `404` when `APP_ENV=production`.
- **Optional cleanup warning:** Vercel notes that `builds` in `backend/vercel.json` overrides dashboard build settings and suggests pinning Python 3.12 in `.python-version` — safe to keep as-is or refine in a follow-up maintenance commit.
