"""Analyst agent — STUB.

Real implementation owned by Member 3. Returns a canned, schema-valid
:class:`AnalyzedPost` per input so downstream agents can be tested
before the real extraction logic + RAG land.
"""

from __future__ import annotations

from agent_system.config import Settings
from agent_system.schemas import AnalyzedPost, RawPost, now_iso


class Analyst:
    """STUB Analyst — Member 3 replaces the body of every public method."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # TODO (Member 3): structured extraction from the post text via Gemini
    # Pro + few-shot examples.
    def analyze(self, post: RawPost) -> AnalyzedPost:
        return AnalyzedPost(
            post_id=post.post_id,
            category="capability",
            key_claim=f"STUB key claim derived from {post.title!r}.",
            practitioner_takeaway=(
                "STUB takeaway — Member 3 replaces this with the builder-action "
                "extracted from the post."
            ),
            ships_in_product=None,
            concepts_introduced=["stub-concept"],
            relation_to_prior=[],
            confidence=0.5,
            evidence_quotes=[
                (post.content[:200] + "...") if len(post.content) > 200 else post.content
            ],
            analyzed_at=now_iso(),
        )

    # TODO (Member 3): bulk path — may be parallelised once real RAG is in.
    def analyze_batch(self, posts: list[RawPost]) -> list[AnalyzedPost]:
        return [self.analyze(p) for p in posts]
