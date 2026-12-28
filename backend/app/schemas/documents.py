"""Pydantic schemas for document ingestion and library endpoints."""

from typing import Literal

from pydantic import BaseModel

ProcessingStatus = Literal["processing", "ready", "failed"]


class DocumentRecord(BaseModel):
    """User-owned document metadata returned by the API."""

    id: str
    user_id: str
    original_filename: str
    mime_type: str | None = None
    processing_status: ProcessingStatus
    error_message: str | None = None
    file_size: int
    page_count: int | None = None
    chunk_count: int = 0
    embedding_model: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class DocumentUploadResponse(BaseModel):
    """Result of uploading and indexing a document."""

    document: DocumentRecord
    duplicate: bool = False
    message: str


class DocumentDeleteResponse(BaseModel):
    """Confirmation after deleting a document and its indexed chunks."""

    deleted: bool
    document_id: str
