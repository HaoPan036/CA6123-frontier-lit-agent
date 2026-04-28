"""Critic agent — STUB.

Real implementation owned by Member 4. Returns a passing
:class:`CriticReport` (no revision needed) so the Orchestrator's
revision loop can be tested with mocked failures while the real
critic is being built.
"""

from __future__ import annotations

from agent_system.config import Settings
from agent_system.schemas import AnalyzedPost, CriticReport, DraftSynthesis


class Critic:
    """STUB Critic — Member 4 replaces ``review`` with real logic."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # TODO (Member 4): for every Claim in the draft, verify against the
    # cited AnalyzedPost; produce per-claim verdicts and a single
    # revision_needed flag.
    def review(
        self, draft: DraftSynthesis, posts: list[AnalyzedPost]
    ) -> CriticReport:
        return CriticReport(
            verdicts=[],
            num_unsupported=0,
            revision_needed=False,
            revision_notes="",
        )
