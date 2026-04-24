"""Orchestrator agent.

Owns intent classification (digest / tracker / comparison / reading_plan),
routing to Scout -> Analyst -> Synthesizer -> Critic, and final assembly of
the ``VerifiedSynthesis``. Also mediates human-in-the-loop checkpoints.

STEP 1 scaffold: class shell only. Method bodies land in STEP 7; real logic is
written by the Orchestrator owner (Hao) starting Week 1 Day 3.
"""

# TODO (STEP 7): class Orchestrator with __init__(settings) and
# run(user_goal: str, profile: UserProfile) -> VerifiedSynthesis.
