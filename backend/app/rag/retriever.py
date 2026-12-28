"""Hybrid vector + full-text document retriever using Reciprocal Rank Fusion."""

import asyncio
import logging

from app.rag.embeddings import EmbeddingProvider
from app.rag.rrf import reciprocal_rank_fusion
from app.repositories.supabase_repo import SupabaseRepository
from app.schemas.research import SourceItem

logger = logging.getLogger("researchpilot.rag.retriever")


class SupabaseDocumentRetriever:
    """Implements DocumentRetrieverProvider using pgvector + PostgreSQL FTS + RRF."""

    def __init__(
        self,
        *,
        repo: SupabaseRepository,
        embeddings: EmbeddingProvider,
        candidate_multiplier: int = 2,
    ) -> None:
        self._repo = repo
        self._embeddings = embeddings
        self._candidate_multiplier = max(1, candidate_multiplier)

    async def retrieve(
        self,
        *,
        query: str,
        document_ids: list[str],
        user_id: str | None,
        limit: int = 5,
    ) -> list[SourceItem]:
        """Retrieve user-scoped document chunks ranked by RRF over semantic + FTS hits."""
        if not user_id:
            logger.warning("Document retrieval skipped: no verified user_id supplied.")
            return []

        cleaned_query = query.strip()
        if not cleaned_query:
            return []

        candidate_limit = max(limit * self._candidate_multiplier, 8)
        query_vector = await self._embeddings.embed_query(cleaned_query)

        vector_task = self._repo.match_chunks_vector(
            query_embedding=query_vector,
            user_id=user_id,
            document_ids=document_ids or None,
            limit=candidate_limit,
        )
        fts_task = self._repo.search_chunks_fts(
            query_text=cleaned_query,
            user_id=user_id,
            document_ids=document_ids or None,
            limit=candidate_limit,
        )
        vector_hits, fts_hits = await asyncio.gather(vector_task, fts_task, return_exceptions=True)

        ranked_lists: list[list[dict[str, object]]] = []
        if isinstance(vector_hits, list):
            ranked_lists.append(vector_hits)
        else:
            logger.warning("Vector search failed: %s", vector_hits)

        if isinstance(fts_hits, list):
            ranked_lists.append(fts_hits)
        else:
            logger.warning("FTS search failed: %s", fts_hits)

        if not ranked_lists:
            return []

        fused = reciprocal_rank_fusion(ranked_lists, id_key="id", k=60, limit=limit)
        sources: list[SourceItem] = []
        for row in fused:
            text = str(row.get("chunk_text") or "").strip()
            if not text:
                continue
            page_raw = row.get("page_number")
            page_number = int(page_raw) if isinstance(page_raw, int) else None
            score_raw = row.get("rrf_score")
            score = float(score_raw) if isinstance(score_raw, (int, float)) else None
            sources.append(
                SourceItem(
                    id="",  # Assigned stably during Retrieval Agent deduplication (D1, D2, ...)
                    kind="document",
                    title=str(row.get("original_filename") or "Uploaded Document"),
                    content=text,
                    document_id=str(row.get("document_id")) if row.get("document_id") else None,
                    page_number=page_number,
                    query=cleaned_query,
                    score=score,
                )
            )
        return sources
