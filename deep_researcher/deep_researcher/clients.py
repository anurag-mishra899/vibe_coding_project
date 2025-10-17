from __future__ import annotations

from langchain_core.embeddings import Embeddings
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from .config import AzureSettings


def create_llm(settings: AzureSettings) -> AzureChatOpenAI:
    """Instantiate the AzureChatOpenAI client."""
    return AzureChatOpenAI(
        temperature=0,
        api_key=settings.api_key,
        azure_endpoint=settings.endpoint,
        openai_api_version=settings.api_version,
        deployment_name=settings.chat_deployment,
    )


def create_embeddings(settings: AzureSettings) -> Embeddings:
    """Instantiate the Azure embeddings client."""
    return AzureOpenAIEmbeddings(
        api_key=settings.api_key,
        azure_endpoint=settings.endpoint,
        azure_deployment=settings.embedding_deployment,
        openai_api_version=settings.api_version,
    )


__all__ = ["create_llm", "create_embeddings"]

