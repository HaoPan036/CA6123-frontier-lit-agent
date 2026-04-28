"""Topic / scope guardrail.

# TODO (Member 4): real implementation per STEP 5 brief.

Blocks queries that try to repurpose the agent for unrelated tasks
(roadmap §4.6 Layer 2). Stub allows everything so development isn't
blocked.
"""

from __future__ import annotations

from agent_system.guardrails.result import GuardrailResult


def is_on_topic(query: str, allowed_topics: list[str] | None = None) -> GuardrailResult:
    """STUB — always returns safe. Member 4 fills in real logic."""

    # TODO (Member 4): cosine-sim against allowed topic embeddings, or a
    # small Gemini-Flash classifier with a deny-list system prompt.
    return GuardrailResult(safe=True)
