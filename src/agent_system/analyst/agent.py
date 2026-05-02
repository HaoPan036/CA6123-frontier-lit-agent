"""Analyst agent — structured extraction from research articles.

Takes a :class:`RawPost` (produced by the Scout) and returns an
:class:`AnalyzedPost` with category, key claim, practitioner takeaway,
concepts introduced, confidence, and evidence quotes.

Uses Gemini Pro via the Google GenAI SDK with JSON response mode for
reliable structured output. Optionally prepends RAG context from
previously analyzed articles for cross-referencing.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from agent_system.config import Settings, get_settings
from agent_system.prompts import load_prompt
from agent_system.schemas import AnalyzedPost, RawPost, now_iso


class Analyst:
    """Gemini-backed Analyst that extracts structured analysis from articles."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings if settings is not None else get_settings()
        self._client: Any = None

    # ------------------------------------------------------------------
    # Lazy Gemini client
    # ------------------------------------------------------------------

    def _get_client(self) -> Any:
        if self._client is None:
            from google.genai import Client

            self._client = Client()
        return self._client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self, post: RawPost) -> AnalyzedPost:
        """Analyze a single article and return structured extraction."""

        from agent_system.analyst.rag import build_rag_prompt, retrieve_context

        context_chunks = retrieve_context(
            f"{post.title} {post.content[:500]}", k=3, settings=self.settings
        )
        rag_context = build_rag_prompt(context_chunks)

        prompt = load_prompt(
            "analyst",
            title=post.title,
            source=post.source,
            content_type=post.content_type,
            content=post.content,
            rag_context=rag_context,
        )

        result = self._call_gemini(prompt)

        return AnalyzedPost(
            post_id=post.post_id,
            category=result.get("category", "capability"),
            key_claim=result.get("key_claim", ""),
            practitioner_takeaway=result.get("practitioner_takeaway", ""),
            ships_in_product=None,
            concepts_introduced=result.get("concepts_introduced", []),
            relation_to_prior=[],
            confidence=float(result.get("confidence", 0.5)),
            evidence_quotes=result.get("evidence_quotes", []),
            analyzed_at=now_iso(),
        )

    def analyze_batch(self, posts: list[RawPost]) -> list[AnalyzedPost]:
        """Analyze multiple articles sequentially."""

        return [self.analyze(p) for p in posts]

    # ------------------------------------------------------------------
    # Gemini invocation
    # ------------------------------------------------------------------

    def _call_gemini(self, prompt: str) -> dict[str, Any]:
        """Call Gemini Pro with JSON response mode and return parsed dict."""

        from google.genai import types as genai_types

        client = self._get_client()
        response = client.models.generate_content(
            model=self.settings.model_pro,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        return json.loads(response.text)