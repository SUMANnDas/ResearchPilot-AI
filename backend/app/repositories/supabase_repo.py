"""Supabase repository isolating all PostgreSQL, pgvector, and Storage queries."""

import asyncio
import logging
from typing import Any

from supabase import Client, create_client

from app.core.config import Settings
from app.providers.gemini import ProviderConfigurationError

logger = logging.getLogger("researchpilot.repositories.supabase")


class SupabaseRepository:
    """Server-side Supabase data access layer enforcing user_id scoping on every call."""

    def __init__(self, settings: Settings) -> None:
        if not settings.is_supabase_configured:
            raise ProviderConfigurationError(
                "Supabase credentials are not configured. Set SUPABASE_URL, SUPABASE_ANON_KEY, "
                "and SUPABASE_SERVICE_ROLE_KEY in backend/.env."
            )
        self._bucket = settings.supabase_storage_bucket
        self._client: Client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )

    @property
    def client(self) -> Client:
        return self._client

    # --- Storage ---

    async def upload_file(self, *, storage_path: str, data: bytes, content_type: str) -> None:
        def _run() -> None:
            self._client.storage.from_(self._bucket).upload(
                path=storage_path,
                file=data,
                file_options={"content-type": content_type, "upsert": "false"},
            )

        await asyncio.to_thread(_run)

    async def delete_file(self, *, storage_path: str) -> None:
        def _run() -> None:
            try:
                self._client.storage.from_(self._bucket).remove([storage_path])
            except Exception as exc:
                logger.warning("Failed to remove storage file %s: %s", storage_path, exc)

        await asyncio.to_thread(_run)

    # --- Documents ---

    async def find_document_by_hash(
        self, *, user_id: str, content_hash: str
    ) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("documents")
                .select("*")
                .eq("user_id", user_id)
                .eq("content_hash", content_hash)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def create_document(self, record: dict[str, Any]) -> dict[str, Any]:
        def _run() -> dict[str, Any]:
            resp = self._client.table("documents").insert(record).execute()
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Failed to create document record.")
            return rows[0]

        return await asyncio.to_thread(_run)

    async def update_document(
        self, *, document_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any]:
        def _run() -> dict[str, Any]:
            resp = (
                self._client.table("documents")
                .update(updates)
                .eq("id", document_id)
                .eq("user_id", user_id)
                .execute()
            )
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Document record not found for update.")
            return rows[0]

        return await asyncio.to_thread(_run)

    async def list_documents(self, *, user_id: str) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            resp = (
                self._client.table("documents")
                .select("*")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            return list(resp.data or [])

        return await asyncio.to_thread(_run)

    async def get_document(self, *, document_id: str, user_id: str) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("documents")
                .select("*")
                .eq("id", document_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def delete_document(self, *, document_id: str, user_id: str) -> dict[str, Any] | None:
        doc = await self.get_document(document_id=document_id, user_id=user_id)
        if not doc:
            return None

        def _run() -> None:
            # Cascades to document_chunks via foreign key.
            (
                self._client.table("documents")
                .delete()
                .eq("id", document_id)
                .eq("user_id", user_id)
                .execute()
            )

        await asyncio.to_thread(_run)
        if doc.get("storage_path"):
            await self.delete_file(storage_path=str(doc["storage_path"]))
        return doc

    # --- Chunks & Hybrid Retrieval ---

    async def insert_chunks(self, rows: list[dict[str, Any]], *, batch_size: int = 50) -> None:
        if not rows:
            return

        def _run() -> None:
            for start in range(0, len(rows), batch_size):
                batch = rows[start : start + batch_size]
                self._client.table("document_chunks").insert(batch).execute()

        await asyncio.to_thread(_run)

    async def match_chunks_vector(
        self,
        *,
        query_embedding: list[float],
        user_id: str,
        document_ids: list[str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            payload: dict[str, Any] = {
                "query_embedding": query_embedding,
                "match_user_id": user_id,
                "match_document_ids": document_ids if document_ids else None,
                "match_count": limit,
            }
            resp = self._client.rpc("match_document_chunks", payload).execute()
            return list(resp.data or [])

        return await asyncio.to_thread(_run)

    async def search_chunks_fts(
        self,
        *,
        query_text: str,
        user_id: str,
        document_ids: list[str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            payload: dict[str, Any] = {
                "query_text": query_text,
                "match_user_id": user_id,
                "match_document_ids": document_ids if document_ids else None,
                "match_count": limit,
            }
            resp = self._client.rpc("search_document_chunks_fts", payload).execute()
            return list(resp.data or [])

        return await asyncio.to_thread(_run)
