"""Output guardrails for final synthesized answers."""

from __future__ import annotations

from agent_system.guardrails.result import GuardrailResult
from agent_system.guardrails.pii import redact_pii
from agent_system.schemas import Claim, DraftSynthesis


def check_claim_citations(draft: DraftSynthesis) -> GuardrailResult:
    """Ensure every claim has at least one supporting post id or quote."""
    missing = []

    for section_index, section in enumerate(draft.sections):
        for claim_index, raw_claim in enumerate(section.get("claims", [])):
            claim = raw_claim if isinstance(raw_claim, Claim) else Claim.from_dict(raw_claim)

            has_post = bool(claim.supporting_post_ids)
            has_quote = bool(claim.supporting_quotes)

            if not has_post and not has_quote:
                missing.append(f"section={section_index}, claim={claim_index}: {claim.text}")

    if missing:
        return GuardrailResult(
            safe=False,
            reason="Missing citation/evidence for claim(s): " + "; ".join(missing),
            sanitized_text=None,
        )

    return GuardrailResult(
        safe=True,
        reason="All claims include supporting evidence.",
        sanitized_text=None,
    )


def check_output_pii(text: str) -> GuardrailResult:
    """Redact PII from final output before display or logging."""
    redacted = redact_pii(text)

    if redacted != text:
        return GuardrailResult(
            safe=True,
            reason="PII redacted from output.",
            sanitized_text=redacted,
        )

    return GuardrailResult(
        safe=True,
        reason="No PII detected in output.",
        sanitized_text=text,
    )