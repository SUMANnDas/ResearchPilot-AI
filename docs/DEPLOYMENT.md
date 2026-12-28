# Deployment Guide — ResearchPilot AI (Vercel)

ResearchPilot AI is deployed as **two separate Vercel projects** from the same GitHub repository:

1. **Frontend Project** — Root Directory: `frontend` (Next.js framework preset).
2. **Backend Project** — Root Directory: `backend` (Python Serverless Functions via `vercel.json`).

## Environment Variables

### Backend Vercel Project
- `APP_ENV=production`
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL`, `GEMINI_EMBEDDING_MODEL`, `GEMINI_EMBEDDING_DIMENSIONS`
- `TAVILY_API_KEY`
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`
- Quota / limit variables from `.env.example`

### Frontend Vercel Project
- `NEXT_PUBLIC_API_BASE_URL=https://<your-backend-domain>`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_SITE_URL=https://<your-frontend-domain>`

Detailed production checklist will be finalized in Phase 6.
