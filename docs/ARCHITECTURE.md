# Architecture — ResearchPilot AI

## High-Level System Design

```text
Next.js Frontend (Vercel)
   │  HTTPS + Supabase JWT (Authorization: Bearer <token>)
   ▼
FastAPI Backend (Vercel Python Serverless)
   ├── Security Layer (JWT verification, ownership checks, rate & quota limits)
   ├── LangGraph Research Engine
   │     START → Planner → Retrieval → Analyst → Evidence Verifier
   │                 ▲                                  │
   │                 └──── insufficient evidence ───────┘ (max 2 retries)
   │                                                    │
   │                                         sufficient / max retries
   │                                                    ▼
   │                                              Report Writer → END
   ├── RAG Pipeline (Extract → Chunk → Embed → Hybrid Vector + FTS + RRF)
   ├── External Providers (Google Gemini API, Tavily Search API)
   └── Repositories → Supabase (PostgreSQL + pgvector + Storage + Auth)
```

## Research Modes

1. **Web Research:** Queries Tavily via Retrieval Agent; attributes claims to `W1..Wn`.
2. **Document Research:** Queries user-scoped `document_chunks` via semantic + PostgreSQL full-text search; attributes claims to `D1..Dn` with page metadata.
3. **Combined Research:** Retrieves from both sources, explicitly separating document evidence, web evidence, synthesis, and unsupported/conflicting claims.

## Security Boundaries

- Frontend receives only `NEXT_PUBLIC_*` variables.
- Backend independently verifies Supabase JWTs and checks user ownership on every resource.
- Supabase Row-Level Security (RLS) enforces isolation at the database layer.
- Source documents and web content are treated as untrusted data with explicit prompt delimiters.
