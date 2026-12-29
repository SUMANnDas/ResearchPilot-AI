# ResearchPilot AI

**Intelligent Research. Reliable Evidence.**

**ResearchPilot AI** (*Intelligent Research. Reliable Evidence.*) is an agentic research and document intelligence platform built with **Next.js**, **FastAPI**, **LangChain**, **LangGraph**, **Google Gemini**, **Tavily**, and **Supabase (PostgreSQL + pgvector + Auth + Storage)**.

## Live Links

- **Web App:** https://researchpilot-ai-theta.vercel.app
- **API Health:** https://researchpilot-ai-api.vercel.app/api/v1/health
- **Repository:** https://github.com/SUMANnDas/ResearchPilot-AI

## Core Research Modes

1. **Web Research** — Plans subtopics, generates targeted queries, searches live web sources via Tavily, verifies evidence support, and produces a structured report with inline citations (`W1`, `W2`, ...).
2. **Document Research** — Extracts text from PDF, DOCX, and TXT files, chunks and embeds content into pgvector, runs hybrid semantic + full-text retrieval, and answers with document & page citations (`D1`, `D2`, ...).
3. **Combined Research** — Synthesizes uploaded documents and web sources while explicitly separating document evidence, web evidence, AI synthesis, and unsupported or conflicting claims.

## Repository Layout

```text
ResearchPilot-AI/
├── frontend/          # Next.js (App Router) + TypeScript + Tailwind CSS
├── backend/           # Python 3.12 + FastAPI + LangGraph + RAG services
├── supabase/
│   └── migrations/    # Version-controlled PostgreSQL / pgvector SQL migrations
├── docs/              # Architecture, development, deployment, and status docs
├── AGENTS.md          # Collaboration & engineering guide for Codex / Antigravity
└── .env.example       # Safe environment variable template
```

## Quick Start

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for local setup instructions.

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

## Status

See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) for current phase progress and pending configuration.
