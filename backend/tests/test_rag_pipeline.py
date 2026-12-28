"""Automated tests for Phase 3 Document Intelligence & Hybrid RAG pipeline.

NOTE: Deterministic fake repo/embeddings/LLM classes below are TEST-ONLY fixtures.
Real PyMuPDF and python-docx binaries are exercised on in-memory sample documents.
"""

import asyncio
import io
import math
from typing import Any, TypeVar

import fitz  # PyMuPDF
import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import Settings
from app.graphs.research_graph import build_research_graph
from app.main import app
from app.rag.chunking import chunk_pages
from app.rag.embeddings import l2_normalize
from app.rag.extraction import DocumentValidationError, extract_document
from app.rag.ingestion import DocumentIngestionService
from app.rag.rrf import reciprocal_rank_fusion
from app.schemas.research import (
    EvidenceAnalysis,
    FindingItem,
    ReportSection,
    ResearchPlan,
    ResearchReport,
    SourceItem,
    VerificationResult,
)

TModel = TypeVar("TModel", bound=BaseModel)


def _make_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Page One: Hybrid RAG combines vector similarity with PostgreSQL full-text search.")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Page Two: Reciprocal Rank Fusion merges ranked lists with k=60.")
    data = doc.tobytes()
    doc.close()
    return data


def _make_sample_docx_bytes() -> bytes:
    doc = DocxDocument()
    doc.add_paragraph("Executive Note on Evidence Verification.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Metric"
    table.rows[0].cells[1].text = "Value"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_pdf_extraction_preserves_page_metadata() -> None:
    pdf_bytes = _make_sample_pdf_bytes()
    extracted = extract_document(
        filename="../folder/research_notes.pdf",
        data=pdf_bytes,
        max_size_bytes=3 * 1024 * 1024,
    )
    assert extracted.original_filename == "research_notes.pdf"
    assert extracted.page_count == 2
    assert len(extracted.pages) == 2
    assert extracted.pages[0].page_number == 1
    assert "Hybrid RAG" in extracted.pages[0].text
    assert extracted.pages[1].page_number == 2
    assert "Reciprocal Rank Fusion" in extracted.pages[1].text


def test_docx_and_txt_extraction() -> None:
    docx_extracted = extract_document(
        filename="brief.docx",
        data=_make_sample_docx_bytes(),
        max_size_bytes=3 * 1024 * 1024,
    )
    assert "Executive Note" in docx_extracted.pages[0].text
    assert "Metric | Value" in docx_extracted.pages[0].text

    txt_extracted = extract_document(
        filename="notes.txt",
        data=b"Line one.\r\n\r\nLine two.",
        max_size_bytes=3 * 1024 * 1024,
    )
    assert txt_extracted.pages[0].page_number is None
    assert "Line one.\n\nLine two." == txt_extracted.pages[0].text


def test_extraction_validation_errors() -> None:
    with pytest.raises(DocumentValidationError, match="Unsupported file type"):
        extract_document(filename="malware.exe", data=b"abc", max_size_bytes=1024)

    with pytest.raises(DocumentValidationError, match="empty"):
        extract_document(filename="empty.txt", data=b"", max_size_bytes=1024)

    with pytest.raises(DocumentValidationError, match="direct upload limit"):
        extract_document(filename="big.txt", data=b"a" * 2048, max_size_bytes=1024)

    # Blank PDF with zero extractable text
    blank_doc = fitz.open()
    blank_doc.new_page()
    blank_bytes = blank_doc.tobytes()
    blank_doc.close()
    with pytest.raises(DocumentValidationError, match="No extractable text"):
        extract_document(filename="blank.pdf", data=blank_bytes, max_size_bytes=1024 * 1024)


def test_chunking_preserves_pages_and_overlap() -> None:
    extracted = extract_document(
        filename="sample.pdf",
        data=_make_sample_pdf_bytes(),
        max_size_bytes=1024 * 1024,
    )
    chunks = chunk_pages(extracted.pages, chunk_size_tokens=20, chunk_overlap_tokens=5)
    assert len(chunks) >= 2
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_l2_normalize_unit_length() -> None:
    vec = l2_normalize([3.0, 4.0, 0.0])
    norm = math.sqrt(sum(v * v for v in vec))
    assert math.isclose(norm, 1.0, rel_tol=1e-6)


def test_rrf_ranks_consensus_chunk_highest() -> None:
    vector_hits = [{"id": "c1", "chunk_text": "alpha"}, {"id": "c2", "chunk_text": "beta"}]
    fts_hits = [{"id": "c3", "chunk_text": "gamma"}, {"id": "c2", "chunk_text": "beta"}]
    fused = reciprocal_rank_fusion([vector_hits, fts_hits], k=60, limit=3)
    assert fused[0]["id"] == "c2"  # present in both lists
    assert len(fused) == 3


class _TestFakeEmbeddings:
    model_name = "test-embed"
    dimensions = 3

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [l2_normalize([1.0, float(i + 1), 0.5]) for i in range(len(texts))]

    async def embed_query(self, text: str) -> list[float]:
        return l2_normalize([1.0, 1.0, 0.5])


class _TestFakeRepo:
    def __init__(self, *, fail_chunks: bool = False) -> None:
        self.fail_chunks = fail_chunks
        self.docs: dict[str, dict[str, Any]] = {}
        self.chunks: list[dict[str, Any]] = []
        self.uploaded_paths: list[str] = []
        self.deleted_paths: list[str] = []

    async def find_document_by_hash(self, *, user_id: str, content_hash: str) -> dict[str, Any] | None:
        for d in self.docs.values():
            if d["user_id"] == user_id and d["content_hash"] == content_hash:
                return d
        return None

    async def upload_file(self, *, storage_path: str, data: bytes, content_type: str) -> None:
        self.uploaded_paths.append(storage_path)

    async def delete_file(self, *, storage_path: str) -> None:
        self.deleted_paths.append(storage_path)

    async def create_document(self, record: dict[str, Any]) -> dict[str, Any]:
        self.docs[record["id"]] = dict(record)
        return dict(record)

    async def update_document(
        self, *, document_id: str, user_id: str, updates: dict[str, Any]
    ) -> dict[str, Any]:
        self.docs[document_id].update(updates)
        return dict(self.docs[document_id])

    async def insert_chunks(self, rows: list[dict[str, Any]], *, batch_size: int = 50) -> None:
        if self.fail_chunks:
            raise RuntimeError("Simulated DB failure")
        self.chunks.extend(rows)

    async def delete_document(self, *, document_id: str, user_id: str) -> dict[str, Any] | None:
        doc = self.docs.pop(document_id, None)
        if doc and doc.get("storage_path"):
            await self.delete_file(storage_path=str(doc["storage_path"]))
        return doc


def test_ingestion_indexes_deduplicates_and_cleans_up_on_failure() -> None:
    settings = Settings(chunk_size_tokens=200, chunk_overlap_tokens=20)
    pdf_bytes = _make_sample_pdf_bytes()

    repo = _TestFakeRepo()
    service = DocumentIngestionService(settings=settings, repo=repo, embeddings=_TestFakeEmbeddings())  # type: ignore[arg-type]

    first = asyncio.run(service.ingest(user_id="u1", filename="rag.pdf", data=pdf_bytes))
    assert first.duplicate is False
    assert first.document.processing_status == "ready"
    assert first.document.chunk_count == 2
    assert len(repo.chunks) == 2

    second = asyncio.run(service.ingest(user_id="u1", filename="rag.pdf", data=pdf_bytes))
    assert second.duplicate is True
    assert second.document.id == first.document.id

    # Failure midway must delete both DB record and uploaded storage object.
    failing_repo = _TestFakeRepo(fail_chunks=True)
    failing_service = DocumentIngestionService(
        settings=settings,
        repo=failing_repo,  # type: ignore[arg-type]
        embeddings=_TestFakeEmbeddings(),
    )
    with pytest.raises(RuntimeError, match="Simulated DB failure"):
        asyncio.run(failing_service.ingest(user_id="u1", filename="rag.pdf", data=pdf_bytes))
    assert failing_repo.docs == {}
    assert len(failing_repo.deleted_paths) == 1


class _TestCombinedLLM:
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
    ) -> TModel:
        if response_model is ResearchPlan:
            return ResearchPlan(
                objective="Combine document and web evidence on hybrid RAG",
                subtopics=["Hybrid RAG"],
                search_queries=["hybrid RAG"],
                requires_web=True,
                requires_documents=True,
            )  # type: ignore[return-value]
        if response_model is EvidenceAnalysis:
            return EvidenceAnalysis(
                summary="Both sources confirm hybrid search merges semantic and keyword signals.",
                findings=[
                    FindingItem(
                        claim="Uploaded notes specify RRF k=60.",
                        evidence_type="direct_evidence",
                        citation_ids=["D1"],
                    ),
                    FindingItem(
                        claim="Web source confirms improved recall.",
                        evidence_type="direct_evidence",
                        citation_ids=["W1"],
                    ),
                ],
            )  # type: ignore[return-value]
        if response_model is VerificationResult:
            return VerificationResult(
                is_sufficient=True,
                supported_claims=["RRF k=60 [D1]", "Improved recall [W1]"],
                summary="All claims supported.",
            )  # type: ignore[return-value]
        if response_model is ResearchReport:
            return ResearchReport(
                title="Combined Hybrid RAG Report",
                executive_summary="Document notes specify RRF k=60 [D1], while web evidence reports stronger recall [W1].",
                sections=[
                    ReportSection(
                        heading="Document vs Web Evidence",
                        content="From document [D1]. From web [W1].",
                    )
                ],
                conclusion="Both evidence sources complement each other [D1, W1].",
            )  # type: ignore[return-value]
        raise AssertionError(response_model)


class _TestDocRetriever:
    async def retrieve(
        self, *, query: str, document_ids: list[str], user_id: str | None, limit: int
    ) -> list[SourceItem]:
        assert user_id == "user-123"
        return [
            SourceItem(
                id="",
                kind="document",
                title="rag_notes.pdf",
                content="Reciprocal Rank Fusion uses k=60.",
                document_id=document_ids[0],
                page_number=2,
            )
        ]


class _TestWebSearch:
    async def search(self, *, query: str, max_results: int) -> list[SourceItem]:
        return [
            SourceItem(
                id="",
                kind="web",
                title="Hybrid Search Benchmarks",
                content="Hybrid search improves recall across enterprise corpora.",
                url="https://example.org/hybrid-benchmarks",
            )
        ]


def test_combined_mode_tracks_document_and_web_citations_separately() -> None:
    graph = build_research_graph(
        llm=_TestCombinedLLM(),
        web_search=_TestWebSearch(),
        document_retriever=_TestDocRetriever(),
    )
    final_state = asyncio.run(
        graph.ainvoke(
            {
                "session_id": "test-combined",
                "user_id": "user-123",
                "query": "Explain hybrid RAG",
                "mode": "combined",
                "document_ids": ["doc-1"],
                "max_retries": 2,
                "web_search_max_results": 4,
                "retrieval_attempts": 0,
                "queries_executed": [],
                "pending_queries": [],
                "progress_events": [],
                "warnings": [],
                "sources": [],
            }
        )
    )
    metrics = final_state["quality_metrics"]
    assert metrics.document_sources == 1
    assert metrics.web_sources == 1
    assert metrics.cited_sources == 2
    assert metrics.citation_coverage_ratio == 1.0
    md = final_state["report"].markdown
    assert "**[D1]** *(Document)* rag_notes.pdf, p. 2" in md
    assert "**[W1]** *(Web)* Hybrid Search Benchmarks — https://example.org/hybrid-benchmarks" in md


def test_documents_endpoint_requires_bearer_token() -> None:
    client = TestClient(app)
    resp = client.get("/api/v1/documents")
    assert resp.status_code == 401
