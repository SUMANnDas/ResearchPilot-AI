# Development Guide — ResearchPilot AI

## Prerequisites

- Python 3.12+
- Node.js 20+ and npm
- Git

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
uvicorn app.main:app --reload --port 8000
```

Health check: `http://localhost:8000/api/v1/health`

Run smoke tests:

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

## Frontend Setup

```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local
npm run dev
```

App URL: `http://localhost:3000`

Note: `frontend/.env.local.example` contains **only** `NEXT_PUBLIC_*` variables. Never copy the root `.env.example` or any backend secrets (`SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`) into `frontend/.env.local`.
