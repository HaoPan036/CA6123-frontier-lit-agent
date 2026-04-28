"""Synthesizer agent — STUB.

Real implementation owned by Member 3. Returns a canned, schema-valid
:class:`DraftSynthesis` so the Critic loop and the Orchestrator's
HITL #2 can be exercised end-to-end before the real templates land.
"""

from __future__ import annotations

from agent_system.config import Settings
from agent_system.schemas import (
    AnalyzedPost,
    Claim,
    DraftSynthesis,
    UserProfile,
    now_iso,
)


class Synthesizer:
    """STUB Synthesizer — Member 3 replaces every public method."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # TODO (Member 3): real template-driven synthesis with RAG grounding.
    def synthesize(
        self,
        posts: list[AnalyzedPost],
        profile: UserProfile,
        synthesis_type: str,
    ) -> DraftSynthesis:
        post_ids = [p.post_id for p in posts]
        claims = [
            Claim(
                text=p.key_claim,
                supporting_post_ids=[p.post_id],
                supporting_quotes=p.evidence_quotes[:1],
            )
            for p in posts
        ]
        valid_types = {"digest", "tracker", "comparison", "reading_plan"}
        return DraftSynthesis(
            synthesis_type=synthesis_type if synthesis_type in valid_types else "digest",
            title=f"STUB {synthesis_type.title()} for {profile.role_target}",
            sections=[
                {
                    "heading": "Headline",
                    "claims": claims,
                    "prose": (
                        "STUB prose — Member 3 fills in the real synthesis. "
                        f"Covers {len(posts)} post(s)."
                    ),
                }
            ],
            posts_covered=post_ids,
            generated_at=now_iso(),
        )

    # TODO (Member 3): apply Critic's revision_notes and re-emit.
    def revise(
        self, draft: DraftSynthesis, critic_notes: str
    ) -> DraftSynthesis:
        return DraftSynthesis(
            synthesis_type=draft.synthesis_type,
            title=f"{draft.title} (revised)",
            sections=draft.sections,
            posts_covered=draft.posts_covered,
            generated_at=now_iso(),
        )
