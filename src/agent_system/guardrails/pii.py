"""PII redaction.

# TODO (Member 4): real implementation per STEP 5 brief.

Scope (per tech_roadmap): redact emails, phone numbers, social handles
from user-supplied profile inputs and from logs before they hit
Langfuse. Until built, this stub returns the input unchanged so the
pipeline runs end-to-end.
"""

from __future__ import annotations


def redact_pii(text: str) -> str:
    """STUB — returns text unchanged. Member 4 fills in real logic."""

    # TODO (Member 4): regex-based redaction for emails / phones / handles
    # at minimum; consider presidio or a tiny model for harder cases.
    return text
