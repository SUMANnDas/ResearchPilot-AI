"""Isolated Gemini embedding provider with batching, retry, and L2 normalization."""

import asyncio
import logging
import math
from typing import Protocol

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import Settings
from app.providers.gemini import ProviderConfigurationError

logger = logging.getLogger("researchpilot.rag.embeddings")


class EmbeddingProvider(Protocol):
    """Protocol decoupling RAG ingestion/retrieval from vendor embedding SDKs."""

    @property
    def model_name(self) -> str: ...

    @property
    def dimensions(self) -> int: ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


def l2_normalize(vector: list[float]) -> list[float]:
    """L2-normalize embedding vectors (recommended for MRL-truncated Gemini embeddings)."""
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


class GeminiEmbeddingProvider:
    """Batching wrapper around GoogleGenerativeAIEmbeddings."""

    def __init__(self, settings: Settings, *, batch_size: int = 32) -> None:
        if not settings.is_gemini_configured:
            raise ProviderConfigurationError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env to generate embeddings."
            )
        self._model_name = settings.gemini_embedding_model
        self._dimensions = settings.gemini_embedding_dimensions
        self._batch_size = max(1, min(batch_size, 100))
        self._timeout_seconds = settings.llm_timeout_seconds
        self._client = GoogleGenerativeAIEmbeddings(
            model=settings.gemini_embedding_model,
            google_api_key=settings.gemini_api_key,
            output_dimensionality=settings.gemini_embedding_dimensions,
        )

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _validate_and_normalize(self, vector: list[float]) -> list[float]:
        if len(vector) != self._dimensions:
            raise ValueError(
                f"Embedding dimension mismatch: expected {self._dimensions}, got {len(vector)} "
                f"from model '{self._model_name}'."
            )
        return l2_normalize(vector)

    async def _embed_batch_with_retry(self, batch: list[str]) -> list[list[float]]:
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                vectors = await asyncio.wait_for(
                    asyncio.to_thread(self._client.embed_documents, batch),
                    timeout=self._timeout_seconds,
                )
                return [self._validate_and_normalize(v) for v in vectors]
            except Exception as exc:
                last_exc = exc
                if attempt < 2:
                    await asyncio.sleep(1.5 * (attempt + 1))
                else:
                    logger.warning("Embedding batch failed after retries: %s", exc)
        assert last_exc is not None
        raise last_exc

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate normalized embeddings in bounded batches."""
        if not texts:
            return []
        all_vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            all_vectors.extend(await self._embed_batch_with_retry(batch))
        return all_vectors

    async def embed_query(self, text: str) -> list[float]:
        """Generate a normalized query embedding."""
        vector = await asyncio.wait_for(
            asyncio.to_thread(self._client.embed_query, text),
            timeout=self._timeout_seconds,
        )
        return self._validate_and_normalize(vector)
