"""Safe document validation and text extraction for PDF, DOCX, and TXT."""

import hashlib
import io
import os
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document as DocxDocument

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails type, size, or content checks."""


@dataclass(frozen=True)
class ExtractedPage:
    """Extracted text segment tied to an optional 1-indexed page number."""

    text: str
    page_number: int | None


@dataclass(frozen=True)
class ExtractedDocument:
    """Normalized extraction result preserving original filename and page metadata."""

    original_filename: str
    extension: str
    content_hash: str
    file_size: int
    page_count: int | None
    pages: list[ExtractedPage]


def compute_content_hash(data: bytes) -> str:
    """Compute SHA-256 hash to prevent duplicate document ingestion."""
    return hashlib.sha256(data).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Preserve readable original filename while stripping path traversal components."""
    base = os.path.basename(filename.replace("\\", "/")).strip()
    return base or "untitled"


def validate_upload(
    *, filename: str, data: bytes, max_size_bytes: int
) -> tuple[str, str]:
    """Validate file extension and size before extraction."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX, TXT."
        )
    if not data:
        raise DocumentValidationError("Uploaded file is empty.")
    if len(data) > max_size_bytes:
        limit_mb = max_size_bytes / (1024 * 1024)
        raise DocumentValidationError(
            f"File exceeds the {limit_mb:.0f} MB direct upload limit."
        )
    return safe_name, ext


def _extract_pdf(data: bytes) -> tuple[list[ExtractedPage], int]:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError("Unable to read PDF file. It may be corrupted or encrypted.") from exc

    try:
        if doc.needs_pass:
            raise DocumentValidationError("Password-protected PDF files are not supported.")
        pages: list[ExtractedPage] = []
        for idx, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            if text:
                pages.append(ExtractedPage(text=text, page_number=idx))
        return pages, len(doc)
    finally:
        doc.close()


def _extract_docx(data: bytes) -> tuple[list[ExtractedPage], int | None]:
    try:
        doc = DocxDocument(io.BytesIO(data))
    except Exception as exc:
        raise DocumentValidationError("Unable to read DOCX file. It may be corrupted.") from exc

    blocks: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            blocks.append(text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                blocks.append(row_text)

    combined = "\n\n".join(blocks).strip()
    pages = [ExtractedPage(text=combined, page_number=None)] if combined else []
    return pages, None


def _extract_txt(data: bytes) -> tuple[list[ExtractedPage], int | None]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = data.decode("latin-1")
        except Exception as exc:
            raise DocumentValidationError("Unable to decode text file.") from exc
    cleaned = text.replace("\r\n", "\n").strip()
    pages = [ExtractedPage(text=cleaned, page_number=None)] if cleaned else []
    return pages, None


def extract_document(
    *, filename: str, data: bytes, max_size_bytes: int
) -> ExtractedDocument:
    """Validate and extract readable text with page metadata from PDF, DOCX, or TXT."""
    safe_name, ext = validate_upload(
        filename=filename,
        data=data,
        max_size_bytes=max_size_bytes,
    )
    if ext == ".pdf":
        pages, page_count = _extract_pdf(data)
    elif ext == ".docx":
        pages, page_count = _extract_docx(data)
    else:
        pages, page_count = _extract_txt(data)

    if not pages:
        raise DocumentValidationError(
            "No extractable text was found in this document (it may be empty or scanned images)."
        )

    return ExtractedDocument(
        original_filename=safe_name,
        extension=ext,
        content_hash=compute_content_hash(data),
        file_size=len(data),
        page_count=page_count,
        pages=pages,
    )
