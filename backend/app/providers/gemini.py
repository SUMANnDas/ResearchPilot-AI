"""Isolated Google Gemini provider using langchain-google-genai."""

import asyncio
import logging
from typing import TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.core.config import Settings

logger = logging.getLogger("researchpilot.providers.gemini")

TModel = TypeVar("TModel", bound=BaseModel)


class ProviderConfigurationError(RuntimeError):
    """Raised when a required external provider credential is missing."""


class GeminiLLMProvider:
    """Wrapper around ChatGoogleGenerativeAI supporting bounded structured outputs."""

    def __init__(self, settings: Settings) -> None:
        if not settings.is_gemini_configured:
            raise ProviderConfigurationError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env to run research."
            )
        self._timeout_seconds = settings.llm_timeout_seconds
        self._model_name = settings.gemini_chat_model
        self._llm = ChatGoogleGenerativeAI(
            model=settings.gemini_chat_model,
            google_api_key=settings.gemini_api_key,
            max_retries=2,
            timeout=settings.llm_timeout_seconds,
        )

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
    ) -> TModel:
        """Invoke Gemini with native JSON schema structured output and bounded retry on 503/429."""
        runnable = self._llm.with_structured_output(response_model, method="json_schema")
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        result: object = None
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                result = await asyncio.wait_for(
                    runnable.ainvoke(messages),
                    timeout=self._timeout_seconds,
                )
                last_exc = None
                break
            except asyncio.TimeoutError as exc:
                logger.warning("Gemini request timed out after %ss (model=%s)", self._timeout_seconds, self._model_name)
                raise TimeoutError(f"Gemini request timed out after {self._timeout_seconds}s.") from exc
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                transient = any(tok in msg for tok in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED"))
                if transient and attempt < 2:
                    delay = 2.0 * (attempt + 1)
                    logger.warning("Transient Gemini error (%s); retrying in %.1fs", msg[:120], delay)
                    await asyncio.sleep(delay)
                    continue
                raise
        if last_exc is not None:
            raise last_exc

        if isinstance(result, response_model):
            return result
        if isinstance(result, dict):
            return response_model.model_validate(result)
        raise ValueError(f"Unexpected structured output type from Gemini: {type(result).__name__}")
