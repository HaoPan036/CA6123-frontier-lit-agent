"""Scout agent.

Plans multi-source retrieval across the frontier AI labs and academic feeds,
calls ``tools`` to fetch + parse content, and emits ``RawPost`` records that
downstream agents consume.

STEP 1 scaffold: class shell only. Real logic is the responsibility of the
Scout owner (Member 2) starting Week 1 Day 3.
"""

# TODO (STEP 7): class Scout with plan_sources(goal, profile) -> SourcePlan
# and fetch(plan) -> list[RawPost].
