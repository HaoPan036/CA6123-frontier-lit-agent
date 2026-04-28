"""Scout agent — STUB.

Real implementation owned by Member 2. The stub returns one canned
RawPost so the rest of the pipeline (Analyst → Synthesizer → Critic →
Orchestrator) can run end-to-end before Scout is real.
"""

from __future__ import annotations

from agent_system.config import Settings
from agent_system.schemas import RawPost, SourcePlan, UserProfile, now_iso


class Scout:
    """STUB Scout — Member 2 replaces the body of every public method."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # TODO (Member 2): real planning step that picks tools (arxiv_search,
    # rss_fetch, fetch_url, ...) based on the goal + profile.
    def plan_sources(self, goal: str, profile: UserProfile) -> SourcePlan:
        return SourcePlan(
            sources_to_query=["anthropic", "openai"],
            time_window_days=7,
            filter_keywords=[
                kw.strip().lower() for kw in (profile.interests or []) if kw.strip()
            ],
            max_posts=10,
        )

    # TODO (Member 2): exercise the source registry tools and return real
    # posts; dedupe by URL + raw_html_hash.
    def fetch(self, plan: SourcePlan) -> list[RawPost]:
        return [
            RawPost(
                post_id="stub-anthropic-001",
                source="anthropic",
                url="https://example.com/stub-anthropic-001",
                title="STUB: Replace with real Anthropic post",
                authors=["Stub Author"],
                published_at="2026-04-25",
                content=(
                    "This is placeholder content returned by Scout's STUB "
                    "implementation. Member 2 swaps this for a real Anthropic "
                    "blog or paper in Week 1."
                ),
                content_type="blog",
                linked_arxiv_ids=[],
                fetched_at=now_iso(),
                raw_html_hash="stub-hash-001",
            ),
        ]
