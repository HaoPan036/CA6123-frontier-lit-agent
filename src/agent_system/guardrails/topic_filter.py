"""Topic filter guardrail.

Rejects user queries that fall outside the allowed-topics whitelist
(frontier AI research). Prevents the system from being asked to summarize,
e.g., personal medical documents that happen to be pasted into the query.

STEP 1 scaffold: interface only. Member 4 fills in in STEP 6.
"""

# TODO (STEP 6 / Member 4): implement
# is_on_topic(query: str, allowed_topics: list[str]) -> GuardrailResult.
