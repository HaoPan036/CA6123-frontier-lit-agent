"""Interface contracts for the agent system.

All dataclasses that agents pass between each other live here. This module is
the single source of truth for data shapes; changing a schema has blast radius
across every agent, so edits should go through a PR review.

STEP 1 scaffold: this file is intentionally empty. The full dataclass set
(UserProfile, RawPost, AnalyzedPost, Claim, DraftSynthesis, ClaimVerdict,
CriticReport, VerifiedSynthesis, AgentTrace) is populated in STEP 2 of the
architecture brief.
"""

# TODO (STEP 2): define dataclasses with type hints, Literal enums,
# to_dict()/from_dict(), and __post_init__ validation for numeric ranges.
