"""Chat orchestration service using Azure OpenAI."""

from __future__ import annotations

from typing import List, Optional

from ..config import Settings, get_settings
from ..llm import AzureOpenAILLM, LLMGenerationError, LLMNotConfiguredError


class ChatService:
    """Coordinates responses through Azure OpenAI."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._llm = AzureOpenAILLM(self._settings)

    def answer(self, question: str, context: Optional[List[dict[str, str]]] = None) -> str:
        """Return the LLM answer for the given question."""
        if not self._llm.is_enabled:
            raise LLMNotConfiguredError("Azure OpenAI credentials missing.")

        try:
            return self._llm.generate_response(question, context=context or [])
        except LLMGenerationError:
            raise

    async def stream_answer(
        self, question: str, context: Optional[List[dict[str, str]]] = None
    ):
        if not self._llm.is_enabled:
            raise LLMNotConfiguredError("Azure OpenAI credentials missing.")

        try:
            async for chunk in self._llm.stream_response(question, context=context or []):
                if chunk:
                    yield chunk
        except LLMGenerationError:
            raise


__all__ = ["ChatService"]
