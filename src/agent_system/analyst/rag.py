"""Retrieval-augmented generation helpers for the Analyst.

Wraps ``storage/vectors.py`` and ``storage/db.py`` to retrieve top-k
similar past articles and build a context string for the Analyst prompt.

Embeddings are computed via Gemini's ``text-embedding-004`` model.
"""

from __future__ import annotations

from typing import Any, Optional

from agent_system.config import Settings, get_settings


def compute_embedding(text: str, settings: Optional[Settings] = None) -> list[float]:
    """Compute a text embedding vector using Gemini's embedding model."""

    from google.genai import Client

    s = settings if settings is not None else get_settings()
    client = Client()
    response = client.models.embed_content(
        model=s.embedding_model,
        contents=[text],
    )
    return list(response.embeddings[0].values)


def retrieve_context(
    query: str,
    k: int = 5,
    settings: Optional[Settings] = None,
) -> list[dict[str, str]]:
    """Find the top-k most relevant past articles for *query*.

    1. Compute an embedding for *query* via Gemini.
    2. Search the ChromaDB vector store for similar :class:`AnalyzedPost` records.
    3. Hydrate each hit from SQLite and return a list of context dicts.
    """

    from agent_system.storage import db as storage_db
    from agent_system.storage.vectors import search_similar

    s = settings if settings is not None else get_settings()
    try:
        embedding = compute_embedding(query, s)
    except Exception:
        return []

    similar = search_similar(query, k=k, embedding=embedding, settings=s)

    results: list[dict[str, str]] = []
    for post in similar:
        raw = storage_db.get_raw_post(post.post_id, settings=s)
        results.append(
            {
                "post_id": post.post_id,
                "title": raw.title if raw else "",
                "content": (raw.content[:500] if raw else ""),
                "category": post.category,
            }
        )
    return results


def build_rag_prompt(context_chunks: list[dict[str, str]]) -> str:
    """Format retrieved context into a string block for prompt injection.

    Returns empty string when *context_chunks* is empty so the Analyst
    prompt degrades gracefully.
    """

    if not context_chunks:
        return ""
    parts = ["Previously analyzed related articles for context:\n"]
    for i, chunk in enumerate(context_chunks, 1):
        title = chunk.get("title", "Untitled")
        content = chunk.get("content", "")[:300]
        parts.append(f"{i}. [{chunk.get('post_id', '')}] {title}\n   {content}\n")
    return "\n".join(parts)