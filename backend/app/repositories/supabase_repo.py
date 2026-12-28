"""Supabase repository isolating all PostgreSQL, pgvector, and Storage queries."""

import asyncio
import logging
from datetime import date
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

    # --- Profiles ---

    async def get_profile(self, *, user_id: str) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("profiles")
                .select("*")
                .eq("id", user_id)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def upsert_profile(
        self, *, user_id: str, display_name: str | None, avatar_url: str | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"id": user_id, "display_name": display_name}
        if avatar_url is not None:
            payload["avatar_url"] = avatar_url

        def _run() -> dict[str, Any]:
            resp = self._client.table("profiles").upsert(payload).execute()
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Failed to save profile.")
            return rows[0]

        return await asyncio.to_thread(_run)

    # --- Usage Tracking & Atomic Quotas ---

    async def get_today_usage(self, *, user_id: str) -> dict[str, Any]:
        today_str = date.today().isoformat()

        def _run() -> dict[str, Any]:
            resp = (
                self._client.table("usage_tracking")
                .select("*")
                .eq("user_id", user_id)
                .eq("usage_date", today_str)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            if rows:
                return rows[0]
            return {
                "user_id": user_id,
                "usage_date": today_str,
                "research_requests": 0,
                "embedding_usage": 0,
            }

        return await asyncio.to_thread(_run)

    async def consume_research_quota(
        self, *, user_id: str, daily_limit: int
    ) -> tuple[bool, int, int]:
        """Atomically increment daily research counter if below daily_limit."""

        def _run() -> tuple[bool, int, int]:
            resp = self._client.rpc(
                "consume_research_quota",
                {"p_user_id": user_id, "p_daily_limit": daily_limit},
            ).execute()
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Quota RPC returned no rows.")
            row = rows[0]
            return (
                bool(row["allowed"]),
                int(row["research_requests"]),
                int(row["remaining"]),
            )

        return await asyncio.to_thread(_run)

    # --- Research Sessions, Reports & Messages ---

    async def create_session(
        self,
        *,
        session_id: str | None,
        user_id: str,
        title: str,
        research_mode: str,
        status: str = "running",
    ) -> dict[str, Any]:
        record: dict[str, Any] = {
            "user_id": user_id,
            "title": title[:160],
            "research_mode": research_mode,
            "status": status,
        }
        if session_id:
            record["id"] = session_id

        def _run() -> dict[str, Any]:
            resp = self._client.table("research_sessions").insert(record).execute()
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Failed to create research session.")
            return rows[0]

        return await asyncio.to_thread(_run)

    async def update_session(
        self, *, session_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("research_sessions")
                .update(updates)
                .eq("id", session_id)
                .eq("user_id", user_id)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def list_sessions(self, *, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            resp = (
                self._client.table("research_sessions")
                .select("*")
                .eq("user_id", user_id)
                .order("updated_at", desc=True)
                .limit(max(1, min(limit, 100)))
                .execute()
            )
            return list(resp.data or [])

        return await asyncio.to_thread(_run)

    async def get_session(self, *, session_id: str, user_id: str) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("research_sessions")
                .select("*")
                .eq("id", session_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def delete_session(self, *, session_id: str, user_id: str) -> bool:
        existing = await self.get_session(session_id=session_id, user_id=user_id)
        if not existing:
            return False

        def _run() -> None:
            (
                self._client.table("research_sessions")
                .delete()
                .eq("id", session_id)
                .eq("user_id", user_id)
                .execute()
            )

        await asyncio.to_thread(_run)
        return True

    async def save_report(
        self,
        *,
        session_id: str,
        user_id: str,
        report_content: dict[str, Any],
        sources: list[dict[str, Any]],
        quality_metrics: dict[str, Any] | None,
    ) -> dict[str, Any]:
        record = {
            "session_id": session_id,
            "user_id": user_id,
            "report_content": report_content,
            "sources": sources,
            "quality_metrics": quality_metrics,
        }

        def _run() -> dict[str, Any]:
            resp = self._client.table("research_reports").insert(record).execute()
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Failed to save research report.")
            return rows[0]

        return await asyncio.to_thread(_run)

    async def get_latest_report(self, *, session_id: str, user_id: str) -> dict[str, Any] | None:
        def _run() -> dict[str, Any] | None:
            resp = (
                self._client.table("research_reports")
                .select("*")
                .eq("session_id", session_id)
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(1)
                .execute()
            )
            rows = resp.data or []
            return rows[0] if rows else None

        return await asyncio.to_thread(_run)

    async def add_message(
        self, *, session_id: str, user_id: str, role: str, content: str
    ) -> dict[str, Any]:
        def _run() -> dict[str, Any]:
            resp = (
                self._client.table("research_messages")
                .insert(
                    {
                        "session_id": session_id,
                        "user_id": user_id,
                        "role": role,
                        "content": content,
                    }
                )
                .execute()
            )
            rows = resp.data or []
            if not rows:
                raise RuntimeError("Failed to save research message.")
            return rows[0]

        return await asyncio.to_thread(_run)

    async def list_messages(self, *, session_id: str, user_id: str) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            resp = (
                self._client.table("research_messages")
                .select("*")
                .eq("session_id", session_id)
                .eq("user_id", user_id)
                .order("created_at", desc=False)
                .execute()
            )
            return list(resp.data or [])

        return await asyncio.to_thread(_run)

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

    async def verify_document_ownership(
        self, *, user_id: str, document_ids: list[str]
    ) -> list[str]:
        """Return list of requested document IDs NOT owned by user_id."""
        if not document_ids:
            return []

        def _run() -> list[str]:
            resp = (
                self._client.table("documents")
                .select("id")
                .eq("user_id", user_id)
                .in_("id", document_ids)
                .execute()
            )
            owned = {str(r["id"]) for r in (resp.data or [])}
            return [did for did in document_ids if did not in owned]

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
