"""Protected document management and RAG ingestion endpoints."""

import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.config import Settings, get_settings
from app.providers.gemini import ProviderConfigurationError
from app.rag.embeddings import GeminiEmbeddingProvider
from app.rag.extraction import DocumentValidationError
from app.rag.ingestion import DocumentIngestionService, _to_document_record
from app.repositories.supabase_repo import SupabaseRepository
from app.schemas.documents import (
    DocumentDeleteResponse,
    DocumentRecord,
    DocumentUploadResponse,
)
from app.security.auth import AuthenticatedUser, get_current_user

logger = logging.getLogger("researchpilot.api.documents")

router = APIRouter(prefix="/documents", tags=["documents"])


def get_supabase_repo(settings: Settings = Depends(get_settings)) -> SupabaseRepository:
    return SupabaseRepository(settings)


def get_ingestion_service(
    settings: Settings = Depends(get_settings),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> DocumentIngestionService:
    embeddings = GeminiEmbeddingProvider(settings)
    return DocumentIngestionService(settings=settings, repo=repo, embeddings=embeddings)


@router.get("", response_model=list[DocumentRecord])
async def list_documents(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> list[DocumentRecord]:
    """List documents owned by the authenticated user."""
    rows = await repo.list_documents(user_id=user.id)
    return [_to_document_record(row) for row in rows]


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    service: DocumentIngestionService = Depends(get_ingestion_service),
) -> DocumentUploadResponse:
    """Validate, extract, chunk, embed, and store a PDF, DOCX, or TXT document."""
    try:
        # Read at most limit + 1 bytes to prevent memory abuse.
        max_bytes = settings.max_upload_size_bytes
        data = await file.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise DocumentValidationError(
                f"File exceeds the {settings.max_upload_size_mb} MB direct upload limit."
            )
        return await service.ingest(
            user_id=user.id,
            filename=file.filename or "untitled",
            data=data,
            content_type=file.content_type,
        )
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ProviderConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception:
        logger.exception("Document upload failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process and index the uploaded document.",
        ) from None


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: SupabaseRepository = Depends(get_supabase_repo),
) -> DocumentDeleteResponse:
    """Delete a user-owned document, its chunks, and its cloud storage object."""
    deleted = await repo.delete_document(document_id=document_id, user_id=user.id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    return DocumentDeleteResponse(deleted=True, document_id=document_id)
