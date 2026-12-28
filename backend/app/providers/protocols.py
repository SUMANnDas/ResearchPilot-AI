"""Provider protocols so LangGraph agents remain decoupled from concrete SDKs."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

from app.schemas.research import SourceItem

TModel = TypeVar("TModel", bound=BaseModel)


class StructuredLLMProvider(Protocol):
    """Protocol for structured LLM invocation."""

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
    ) -> TModel: ...


class WebSearchProvider(Protocol):
    """Protocol for live web search retrieval."""

    async def search(
        self,
        *,
        query: str,
        max_results: int,
    ) -> list[SourceItem]: ...


class DocumentRetrieverProvider(Protocol):
    """Protocol for user-scoped document RAG retrieval (implemented in Phase 3)."""

    async def retrieve(
        self,
        *,
        query: str,
        document_ids: list[str],
        user_id: str | None,
        limit: int,
    ) -> list[SourceItem]: ...
