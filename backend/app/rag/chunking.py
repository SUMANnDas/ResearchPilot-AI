"""Configurable token-aware, structure-preserving text chunker."""

from dataclasses import dataclass

from app.rag.extraction import ExtractedPage


@dataclass(frozen=True)
class DocumentChunkData:
    """Single chunk ready for embedding and pgvector insertion."""

    chunk_index: int
    text: str
    page_number: int | None
    token_count: int


def _count_tokens(text: str) -> int:
    """Estimate token count cleanly without relying on online tokenizer downloads."""
    # ~4 chars per token heuristic works reliably offline/serverless and matches Gemini/English closely.
    return max(1, (len(text) + 3) // 4) if text else 0


def _split_paragraphs(text: str) -> list[str]:
    """Split text on blank lines first, falling back to single newlines."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if len(paragraphs) > 1:
        return paragraphs
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    return lines if lines else [text.strip()]


def _split_long_unit(unit: str, max_chars: int) -> list[str]:
    """Split an oversized paragraph on sentence/word boundaries."""
    if len(unit) <= max_chars:
        return [unit]
    pieces: list[str] = []
    words = unit.split()
    current: list[str] = []
    current_len = 0
    for word in words:
        word_len = len(word) + (1 if current else 0)
        if current and current_len + word_len > max_chars:
            pieces.append(" ".join(current))
            current = [word]
            current_len = len(word)
        else:
            current.append(word)
            current_len += word_len
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_pages(
    pages: list[ExtractedPage],
    *,
    chunk_size_tokens: int = 800,
    chunk_overlap_tokens: int = 100,
) -> list[DocumentChunkData]:
    """Split extracted pages into overlapping chunks while preserving page metadata."""
    if chunk_size_tokens <= 0:
        raise ValueError("chunk_size_tokens must be positive.")
    if chunk_overlap_tokens < 0 or chunk_overlap_tokens >= chunk_size_tokens:
        raise ValueError("chunk_overlap_tokens must be >= 0 and < chunk_size_tokens.")

    max_chars = chunk_size_tokens * 4
    overlap_chars = chunk_overlap_tokens * 4
    chunks: list[DocumentChunkData] = []
    chunk_index = 0

    for page in pages:
        raw_units = _split_paragraphs(page.text)
        units: list[str] = []
        for raw in raw_units:
            units.extend(_split_long_unit(raw, max_chars))

        buffer = ""
        for unit in units:
            candidate = f"{buffer}\n\n{unit}".strip() if buffer else unit
            if len(candidate) <= max_chars:
                buffer = candidate
                continue

            if buffer:
                chunks.append(
                    DocumentChunkData(
                        chunk_index=chunk_index,
                        text=buffer,
                        page_number=page.page_number,
                        token_count=_count_tokens(buffer),
                    )
                )
                chunk_index += 1
                overlap_tail = buffer[-overlap_chars:].strip() if overlap_chars > 0 else ""
                # Start overlap on a clean word boundary when possible.
                if overlap_tail and " " in overlap_tail:
                    overlap_tail = overlap_tail.split(" ", 1)[1].strip()
                buffer = f"{overlap_tail}\n\n{unit}".strip() if overlap_tail else unit
                if len(buffer) > max_chars:
                    # Trim overlap if combining with unit still exceeds target.
                    buffer = unit
            else:
                buffer = unit

        if buffer:
            chunks.append(
                DocumentChunkData(
                    chunk_index=chunk_index,
                    text=buffer,
                    page_number=page.page_number,
                    token_count=_count_tokens(buffer),
                )
            )
            chunk_index += 1

    return chunks
