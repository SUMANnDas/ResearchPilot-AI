"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Environment-driven application configuration."""

    model_config = SettingsConfigDict(
        env_file=_BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "ResearchPilot AI"
    app_env: str = "development"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000"

    # Google Gemini
    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_embedding_dimensions: int = Field(default=768, ge=128, le=3072)

    # Tavily Search
    tavily_api_key: str = ""

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "research-documents"

    # RAG & Workflow Limits
    chunk_size_tokens: int = Field(default=800, ge=100, le=4000)
    chunk_overlap_tokens: int = Field(default=100, ge=0, le=1000)
    max_retrieval_retries: int = Field(default=2, ge=0, le=5)
    max_research_requests_per_day: int = Field(default=3, ge=1, le=1000)
    max_upload_size_mb: int = Field(default=3, ge=1, le=50)
    max_documents_per_session: int = Field(default=5, ge=1, le=20)
    research_timeout_seconds: int = Field(default=120, ge=15, le=300)
    llm_timeout_seconds: int = Field(default=45, ge=5, le=180)
    web_search_max_results: int = Field(default=6, ge=1, le=20)

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins cleanly."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def is_tavily_configured(self) -> bool:
        return bool(self.tavily_api_key.strip())

    @property
    def is_supabase_configured(self) -> bool:
        return bool(
            self.supabase_url.strip()
            and self.supabase_anon_key.strip()
            and self.supabase_service_role_key.strip()
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
