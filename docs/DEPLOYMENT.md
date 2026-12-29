# Deployment Guide — ResearchPilot AI (Vercel + Supabase)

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
   - **Site URL:** `https://<your-frontend-domain>`
   - **Redirect URLs:** add both:
     - `http://localhost:3000/auth/callback`
     - `https://<your-frontend-domain>/auth/callback`
5. *(Optional)* Enable **Google** under **Authentication → Providers** using your Google Cloud OAuth Client ID and Secret, setting the authorized redirect URI shown in Supabase.

---

## 2. Backend Vercel Project (`backend/`)

1. Import the GitHub repository in Vercel.
2. Set **Root Directory** to `backend`.
3. Vercel detects `backend/vercel.json` (`@vercel/python`, `maxDuration: 60` — increase if your Vercel plan supports longer execution for multi-retry research runs).
4. Configure **Environment Variables** (Production & Preview):

| Variable | Description |
|---|---|
| `APP_ENV` | `production` |
| `CORS_ORIGINS` | `https://<your-frontend-domain>` (comma-separated if multiple) |
| `GEMINI_API_KEY` | Google AI Studio API key (**secret**) |
| `GEMINI_CHAT_MODEL` | `gemini-3.5-flash-lite` |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` |
| `GEMINI_EMBEDDING_DIMENSIONS` | `768` |
| `TAVILY_API_KEY` | Tavily Search API key (**secret**) |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key (**secret — never expose to frontend**) |
| `SUPABASE_STORAGE_BUCKET` | `research-documents` |
| `MAX_RESEARCH_REQUESTS_PER_DAY` | `3` |
| `MAX_UPLOAD_SIZE_MB` | `3` |
| `MAX_DOCUMENTS_PER_SESSION` | `5` |
| `MAX_RETRIEVAL_RETRIES` | `2` |
| `RESEARCH_TIMEOUT_SECONDS` | `55` (recommended to stay under Vercel `maxDuration`) |
| `LLM_TIMEOUT_SECONDS` | `30` |

5. Deploy and verify `GET https://<your-backend-domain>/api/v1/health` returns `status: "ok"` and all three integration flags `true`.

---

## 3. Frontend Vercel Project (`frontend/`)

1. Import the **same** GitHub repository as a second Vercel project.
2. Set **Root Directory** to `frontend` (Next.js preset detected automatically).
3. Configure **Environment Variables** (public only):

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://<your-backend-domain>` |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon key |
| `NEXT_PUBLIC_SITE_URL` | `https://<your-frontend-domain>` |

4. Deploy and confirm HTTPS security headers are active.

---

## 4. Serverless Compatibility Notes

- **No local disk persistence:** File extraction (`PyMuPDF`, `python-docx`) and PDF export (`ReportLab`) run strictly in memory (`io.BytesIO`); original files and chunks live in Supabase Storage & PostgreSQL/pgvector.
- **Lean production dependencies:** `pytest` is isolated in `backend/requirements-dev.txt` so it is excluded from the Vercel Python deployment bundle.
- **Note on `maxDuration`:** On Vercel Hobby plans, serverless function duration may be shorter than 60s. If long research runs time out in production, set `MAX_RETRIEVAL_RETRIES=1` and `RESEARCH_TIMEOUT_SECONDS=45` or upgrade the Vercel plan.
- **API Docs disabled in production:** FastAPI Swagger `/docs` is automatically disabled when `APP_ENV=production`.

---

## 5. Post-Deployment Smoke Checklist

- [ ] `GET /api/v1/health` shows `gemini: true`, `tavily: true`, `supabase: true`.
- [ ] Unauthenticated `GET /api/v1/sessions` returns `401`.
- [ ] Signup → email verification link → lands cleanly on `/dashboard` (session persists on refresh).
- [ ] Google OAuth login (if enabled) shows display name/initials in header.
- [ ] Web research completes with real `W1..Wn` citations and persists in History.
- [ ] Document upload (≤ 3 MB PDF) indexes chunks, Document & Combined research cite `D1` with page numbers.
- [ ] PDF export downloads a valid formatted PDF.
- [ ] 4th research request on the same day returns HTTP `429`.
- [ ] Mobile viewport renders cleanly with collapsible navigation drawer and no horizontal overflow.
