from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from typing import Iterable, List, Literal, Sequence

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, InjectedToolArg, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing_extensions import Annotated
from tavily import AsyncTavilyClient

TAVILY_SEARCH_DESCRIPTION = (
    "A search engine optimised for comprehensive, accurate, and trusted results. "
    "Use it for current events or topical research."
)


@dataclass(slots=True)
class TavilySearchService:
    """Fetch, deduplicate, and rank web results with embeddings support."""

    embeddings: Embeddings
    client: AsyncTavilyClient = AsyncTavilyClient()

    async def fetch(
        self,
        queries: Sequence[str],
        *,
        max_results: int,
        topic: Literal["general", "news", "finance"],
        include_raw_content: bool = True,
    ) -> list[dict]:
        tasks = [
            self.client.search(
                query,
                max_results=max_results,
                include_raw_content=include_raw_content,
                topic=topic,
            )
            for query in queries
        ]
        return await asyncio.gather(*tasks)

    async def search(
        self,
        queries: Sequence[str],
        *,
        max_results: int,
        topic: Literal["general", "news", "finance"],
        include_raw_content: bool = True,
    ) -> str:
        search_results = await self.fetch(
            queries,
            max_results=max_results,
            topic=topic,
            include_raw_content=include_raw_content,
        )

        deduped_results = deduplicate_results(search_results)
        ranked_docs = rerank_documents(self.embeddings, deduped_results)

        return format_documents(ranked_docs)


def deduplicate_results(raw_results: Iterable[dict]) -> dict[str, dict]:
    """Deduplicate results across queries using the URL as the key."""
    unique_results: dict[str, dict] = {}
    for response in raw_results:
        for result in response.get("results", []):
            url = result["url"]
            if url not in unique_results:
                unique_results[url] = {
                    **result,
                    "query": response.get("query", ""),
                }
    return unique_results


def rerank_documents(
    embeddings: Embeddings,
    results: dict[str, dict],
    *,
    chunk_size: int = 1500,
    chunk_overlap: int = 200,
    max_chunks: int = 5,
) -> list[Document]:
    """Split web content, embed it, and return stitched documents per URL."""
    if not results:
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )

    documents: list[Document] = []
    for result in results.values():
        page_content = result.get("raw_content") or result.get("content") or ""
        documents.append(
            Document(
                page_content=page_content,
                metadata={"url": result["url"], "title": result.get("title", "")},
            )
        )

    all_splits = splitter.split_documents(documents)
    if not all_splits:
        return documents

    vector_store = InMemoryVectorStore(embeddings)
    vector_store.add_documents(all_splits)

    ranked: list[Document] = []
    seen_queries = dict.fromkeys(
        result.get("query", "") for result in results.values() if result.get("query")
    )
    for query in seen_queries:
        query_docs = vector_store.similarity_search(query, k=max_chunks)
        ranked.extend(query_docs)

    if not ranked:
        ranked = vector_store.similarity_search(documents[0].page_content, k=max_chunks)

    stitched = stitch_documents_by_url(ranked)
    if stitched:
        return stitched
    return ranked


def stitch_documents_by_url(documents: Iterable[Document]) -> list[Document]:
    url_to_docs: dict[str, list[Document]] = {}
    url_to_hashes: dict[str, set[str]] = {}

    for doc in documents:
        url = doc.metadata.get("url", "")
        snippet_hash = hashlib.sha256(doc.page_content.encode()).hexdigest()

        if url not in url_to_docs:
            url_to_docs[url] = []
            url_to_hashes[url] = set()

        if snippet_hash in url_to_hashes[url]:
            continue

        url_to_docs[url].append(doc)
        url_to_hashes[url].add(snippet_hash)

    stitched: list[Document] = []
    for docs in url_to_docs.values():
        if not docs:
            continue
        stitched.append(
            Document(
                page_content="\n\n".join(
                    [f"...{doc.page_content}..." for doc in docs]
                ),
                metadata=docs[0].metadata,
            )
        )
    return stitched


def format_documents(documents: Sequence[Document]) -> str:
    if not documents:
        return "No valid search results found."

    formatted = ["Search results:"]
    for index, document in enumerate(documents, start=1):
        url = document.metadata.get("url", "Unknown URL")
        title = document.metadata.get("title", "Untitled")
        formatted.append(f"\n--- SOURCE {index}: {title} ---")
        formatted.append(f"URL: {url}\n")
        formatted.append("SUMMARY:\n")
        formatted.append(f"{document.page_content}\n")
        formatted.append("-" * 80)
    return "\n".join(formatted)


def make_tavily_search_tool(service: TavilySearchService) -> BaseTool:
    """Expose the Tavily service as a LangChain tool."""

    @tool(description=TAVILY_SEARCH_DESCRIPTION)
    async def tavily_search(
        queries: List[str],
        max_results: Annotated[int, InjectedToolArg] = 5,
        topic: Annotated[Literal["general", "news", "finance"], InjectedToolArg] = "general",
        config: RunnableConfig | None = None,
    ) -> str:
        return await service.search(
            queries,
            max_results=max_results,
            topic=topic,
        )

    return tavily_search


__all__ = [
    "TavilySearchService",
    "make_tavily_search_tool",
    "format_documents",
    "rerank_documents",
    "stitch_documents_by_url",
]
