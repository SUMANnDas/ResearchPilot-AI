# Project Status — ResearchPilot AI

Last Updated: 2026-12-28

## Current Phase

**Phase 3 — Document Intelligence & Hybrid RAG** (Code & Automated Tests Complete; live Supabase/Gemini verification pending credentials) → Ready for **Phase 4 — Authentication & Persistent Storage**

## Completed Features

- **Phase 1 — Project Initialization**
  - Monorepo structure, docs, `.env.example`, `.gitignore`, `AGENTS.md`, FastAPI core, Next.js 16.5.3 shell.
- **Phase 2 — AI Research Engine**
  - Isolated Gemini & Tavily providers, typed LangGraph 5-agent `StateGraph` (`planner → retrieval → analyst → verifier → writer`), conditional retry loop capped at `max_retrieval_retries` (default 2), untrusted-source delimiters, citation ID validation/stripping, body-only grounding metrics, and `POST /api/v1/research/run` + `/stream` (SSE).
- **Phase 3 — Document Intelligence & Hybrid RAG**
  - Dependencies added: `pymupdf` 1.28.2, `python-docx` 1.2.0, `python-multipart` 0.0.37, `supabase` 2.34.3.
  - Switched default embedding model to **`gemini-embedding-001`** (`output_dimensionality=768`) with automatic L2 normalization for accurate cosine similarity on MRL-truncated vectors.
  - Version-controlled SQL migration (`supabase/migrations/001_initial_schema.sql`): `profiles` (with `handle_new_user` trigger), `research_sessions`, `documents`, `document_chunks` (`vector(768)` + generated `fts tsvector` + HNSW & GIN indexes), `research_reports`, `research_messages`, `usage_tracking`, RLS policies on every table, and hybrid search RPCs (`match_document_chunks`, `search_document_chunks_fts`).
  - Document extraction (`app/rag/extraction.py`): PDF (PyMuPDF, preserves 1-indexed page numbers), DOCX (paragraphs + tables), TXT, SHA-256 content hash, extension/size/empty/encrypted validation.
  - Configurable token-aware chunker (`app/rag/chunking.py`): default 800 tokens / 100 overlap, preserving page numbers.
  - Embedding provider (`app/rag/embeddings.py`): batching, retries, dimension check, L2 normalization.
  - Reciprocal Rank Fusion (`app/rag/rrf.py`): merges semantic vector hits + PostgreSQL FTS hits with `k=60`.
  - Supabase repository (`app/repositories/supabase_repo.py`), `SupabaseDocumentRetriever` (`app/rag/retriever.py`) wired into `ResearchService`, and `DocumentIngestionService` (`app/rag/ingestion.py`) with duplicate detection and partial-failure cleanup.
  - Supabase JWT verification guard (`app/security/auth.py`) protecting `GET /api/v1/documents`, `POST /api/v1/documents/upload`, and `DELETE /api/v1/documents/{document_id}` (`app/api/documents.py`).
  - Automated tests (`backend/tests/test_rag_pipeline.py`) exercising real PyMuPDF & `python-docx` extraction, RRF, ingestion rollback, Combined Research (`D1` + `W1`), and `401` auth checks.

## Planned Phases

- **Phase 1:** Project Initialization (done)
- **Phase 2:** AI Research Engine (code & tests done; live test pending keys)
- **Phase 3:** Document Intelligence & Hybrid RAG (code & tests done; live test pending Supabase + Gemini keys)
- **Phase 4:** Authentication & Persistent Storage (sessions, reports, follow-up messages, daily usage quota enforcement, profile API, Google OAuth setup)
- **Phase 5:** Professional Frontend (Landing, Auth, Dashboard, Workspace, Library, History, Settings)
- **Phase 6:** Public Deployment Preparation (Vercel configs, CORS, env vars, serverless hardening)
- **Phase 7:** Final Validation & MVP Release

## Pending External Configuration

- `GEMINI_API_KEY` (required for live chat & embeddings)
- `TAVILY_API_KEY` (required for live web/combined research)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (required for live auth, DB, storage, and pgvector)
- Apply `supabase/migrations/001_initial_schema.sql` in Supabase SQL Editor and create private Storage bucket `research-documents`.
- Google OAuth credentials in Supabase (optional for Phase 4).

## Technical Decisions

- **Embedding Model:** Updated from legacy `text-embedding-004` to `gemini-embedding-001` with `output_dimensionality=768` + L2 normalization to match pgvector `vector(768)` and current Google Gemini docs.
- **Hybrid Search:** Semantic cosine RPC + PostgreSQL `websearch_to_tsquery` FTS RPC fused in Python via standard RRF (`k=60`) for transparent ranking and clean unit testing.
- **Security Early:** Added `get_current_user` Supabase JWT verification in Phase 3 so document endpoints are never exposed without auth.

## Known Issues

- Live external API tests await `backend/.env` credentials and applying `001_initial_schema.sql` in Supabase.

## Next Recommended Task

Begin **Phase 4 — Authentication & Persistent Storage**: add profile endpoints, research session/report/message persistence, server-side daily usage quota enforcement (`3/day`), PDF report export (ReportLab), and Supabase Auth integration helpers for the frontend.
