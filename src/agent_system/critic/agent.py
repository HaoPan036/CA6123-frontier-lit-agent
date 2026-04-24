"""Critic agent.

Audits a ``DraftSynthesis`` for hallucinations, claim-source alignment, and
inter-lab disagreements. Emits a ``CriticReport`` with per-claim verdicts; the
Orchestrator uses the report to decide whether to accept the draft, request a
revision, or escalate to the human reviewer.

STEP 1 scaffold: class shell only. Logic authored by Member 4.
"""

# TODO (STEP 7): class Critic with
# review(draft: DraftSynthesis, posts: list[AnalyzedPost]) -> CriticReport.
