"""Prompt-injection guardrail.

Detects attempts to override system prompts inside fetched web content (the
most realistic injection vector for this project: an AI-lab blog post with
hidden "ignore previous instructions"). Returns a ``GuardrailResult`` that
either passes the text through or sanitizes it.

STEP 1 scaffold: interface only; the implementation is a Member 4 task in
STEP 6.
"""

# TODO (STEP 6 / Member 4): define GuardrailResult dataclass and implement
# check_injection(text: str) -> GuardrailResult. Start with a stub that
# always returns safe=True.
