"""OpenAI LLM integration for the chatbot."""

from __future__ import annotations

from typing import Any, Iterable, List

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from .config import Settings


class LLMNotConfiguredError(RuntimeError):
    """Raised when the LLM is invoked without credentials configured."""


class LLMGenerationError(RuntimeError):
    """Raised when the LLM call fails for an unexpected reason."""


class AzureOpenAILLM:
    """LangChain-powered Azure OpenAI client."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._llm: AzureChatOpenAI | None = None

        if settings.azure_configured:
            self._llm = AzureChatOpenAI(
                azure_deployment=settings.azure_openai_deployment,
                azure_endpoint=settings.azure_openai_endpoint,
                openai_api_key=settings.azure_openai_api_key,
                openai_api_version=settings.azure_openai_api_version,
                temperature=0.4,
            )

    def _build_messages(
        self,
        question: str,
        context: Iterable[dict[str, str]] | None = None,
    ) -> List[Any]:
        messages: List[Any] = [SystemMessage(content=self._settings.system_prompt)]
        if context:
            for item in context:
                user_content = item.get("user")
                assistant_content = item.get("assistant")
                if user_content:
                    messages.append(HumanMessage(content=user_content))
                if assistant_content:
                    messages.append(AIMessage(content=assistant_content))
        messages.append(HumanMessage(content=question))
        return messages

    @property
    def is_enabled(self) -> bool:
        return self._llm is not None

    def generate_response(
        self, question: str, context: Iterable[dict[str, str]] | None = None
    ) -> str:
        if not self._llm:
            raise LLMNotConfiguredError("Azure OpenAI credentials missing.")

        messages = self._build_messages(question, context)
        try:
            result = self._llm.invoke(messages)
        except Exception as exc:  # pragma: no cover - network errors
            raise LLMGenerationError("Azure OpenAI call failed.") from exc

        content = getattr(result, "content", None)
        if content:
            return content
        if isinstance(result, str):
            return result
        return str(result) or "I'm sorry, I don't have an answer right now."

    async def stream_response(
        self, question: str, context: Iterable[dict[str, str]] | None = None
    ):
        if not self._llm:
            raise LLMNotConfiguredError("Azure OpenAI credentials missing.")

        messages = self._build_messages(question, context)

        try:
            async for chunk in self._llm.astream(messages):
                content = getattr(chunk, "content", None)
                if content:
                    yield content
        except Exception as exc:  # pragma: no cover
            raise LLMGenerationError("Azure OpenAI call failed.") from exc


__all__ = ["AzureOpenAILLM", "LLMNotConfiguredError", "LLMGenerationError"]
