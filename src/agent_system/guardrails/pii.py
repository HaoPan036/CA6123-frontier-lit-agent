"""PII redaction guardrail.

Scans text for email addresses, phone numbers, and other personally
identifiable strings, and returns a redacted copy. Used on user-supplied
profile text before it is embedded in any prompt.

STEP 1 scaffold: interface only. Member 4 fills in in STEP 6.
"""

# TODO (STEP 6 / Member 4): implement redact_pii(text: str) -> str.
