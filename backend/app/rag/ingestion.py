"""Document ingestion pipeline with duplicate detection and failure cleanup."""

import logging
import mimetypes
import uuid

from app.core.config import Settings
from app.rag.chunking import chunk_pages
from app.rag.embeddings import EmbeddingProvider
from app.rag.extraction import extract_document
from app.repositories.supabase_repo import SupabaseRepository
from app.schemas.documents import DocumentRecord, DocumentUploadResponse

logger = logging.getLogger("researchpilot.rag.ingestion")


def _to_document_record(row: dict[str, object]) -> DocumentRecord:
    return DocumentRecord(
        id=str(row["id"]),
        user_id=str(row["user_id"]),
        original_filename=str(row["original_filename"]),
        mime_type=str(row["mime_type"]) if row.get("mime_type") else None,
        processing_status=str(row.get("processing_status") or "processing"),  # type: ignore[arg-type]
        error_message=str(row["error_message"]) if row.get("error_message") else None,
        file_size=int(row.get("file_size") or 0),  # type: ignore[arg-type]
        page_count=int(row["page_count"]) if isinstance(row.get("page_count"), int) else None,
        chunk_count=int(row.get("chunk_count") or 0),  # type: ignore[arg-type]
        embedding_model=str(row["embedding_model"]) if row.get("embedding_model") else None,
        created_at=str(row["created_at"]) if row.get("created_at") else None,
        updated_at=str(row["updated_at"]) if row.get("updated_at") else None,
    )


class DocumentIngestionService:
    """Validates, extracts, chunks, embeds, and indexes uploaded documents safely."""

    def __init__(
        self,
        *,
        settings: Settings,
        repo: SupabaseRepository,
        embeddings: EmbeddingProvider,
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._embeddings = embeddings

    async def ingest(
        self,
        *,
        user_id: str,
        filename: str,
        data: bytes,
        content_type: str | None = None,
    ) -> DocumentUploadResponse:
        """Process an uploaded file and clean up partial state on any error."""
        extracted = extract_document(
            filename=filename,
            data=data,
            max_size_bytes=self._settings.max_upload_size_bytes,
        )

        # Prevent duplicate ingestion per user via SHA-256 content hash.
        existing = await self._repo.find_document_by_hash(
            user_id=user_id,
            content_hash=extracted.content_hash,
        )
        if existing and existing.get("processing_status") == "ready":
            return DocumentUploadResponse(
                document=_to_document_record(existing),
                duplicate=True,
                message="This document is already indexed in your library.",
            )

        document_id = str(uuid.uuid4())
        storage_path = f"{user_id}/{document_id}/{extracted.original_filename}"
        resolved_mime = (
            content_type
            or mimetypes.guess_type(extracted.original_filename)[0]
            or "application/octet-stream"
        )

        # If a previous attempt with the same hash failed, delete it before retrying.
        if existing and existing.get("id"):
            await self._repo.delete_document(document_id=str(existing["id"]), user_id=user_id)

        storage_uploaded = False
        db_created = False
        try:
            chunks = chunk_pages(
                extracted.pages,
                chunk_size_tokens=self._settings.chunk_size_tokens,
                chunk_overlap_tokens=self._settings.chunk_overlap_tokens,
            )
            vectors = await self._embeddings.embed_documents([c.text for c in chunks])

            await self._repo.upload_file(
                storage_path=storage_path,
                data=data,
                content_type=resolved_mime,
            )
            storage_uploaded = True

            doc_row = await self._repo.create_document(
                {
                    "id": document_id,
                    "user_id": user_id,
                    "original_filename": extracted.original_filename,
                    "storage_path": storage_path,
                    "mime_type": resolved_mime,
                    "content_hash": extracted.content_hash,
                    "processing_status": "processing",
                    "file_size": extracted.file_size,
                    "page_count": extracted.page_count,
                    "chunk_count": 0,
                    "embedding_model": self._embeddings.model_name,
                }
            )
            db_created = True

            chunk_rows = [
                {
                    "user_id": user_id,
                    "document_id": document_id,
                    "chunk_index": chunk.chunk_index,
                    "chunk_text": chunk.text,
                    "page_number": chunk.page_number,
                    "embedding": vector,
                    "embedding_model": self._embeddings.model_name,
                    "metadata": {
                        "original_filename": extracted.original_filename,
                        "extension": extracted.extension,
                        "token_count": chunk.token_count,
                    },
                }
                for chunk, vector in zip(chunks, vectors, strict=True)
            ]
            await self._repo.insert_chunks(chunk_rows)

            ready_row = await self._repo.update_document(
                document_id=document_id,
                user_id=user_id,
                updates={
                    "processing_status": "ready",
                    "chunk_count": len(chunk_rows),
                    "error_message": None,
                },
            )
            return DocumentUploadResponse(
                document=_to_document_record(ready_row),
                duplicate=False,
                message=f"Indexed {len(chunk_rows)} chunks from '{extracted.original_filename}'.",
            )
        except Exception:
            logger.exception("Document ingestion failed; cleaning up partial state.")
            if db_created:
                await self._repo.delete_document(document_id=document_id, user_id=user_id)
            elif storage_uploaded:
                await self._repo.delete_file(storage_path=storage_path)
            raise
