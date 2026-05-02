"""Critic agent v0.

Checks each claim in a DraftSynthesis against its cited evidence.
This first version is rule-based so it is cheap, deterministic, and easy to test.
"""

from __future__ import annotations

from agent_system.config import Settings
from agent_system.schemas import (
    AnalyzedPost,
    Claim,
    ClaimVerdict,
    CriticReport,
    DraftSynthesis,
)


class Critic:
    """Claim-level critic for hallucination and overclaim detection."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def review(
        self,
        draft: DraftSynthesis,
        posts: list[AnalyzedPost],
    ) -> CriticReport:
        verdicts: list[ClaimVerdict] = []

        post_lookup = {p.post_id: p for p in posts}

        for claim in self._iter_claims(draft):
            evidence = self._collect_evidence(claim, post_lookup)
            verdict = self._judge_claim(claim.text, evidence)
            corrected_text = self._corrected_text(claim.text, verdict)

            verdicts.append(
                ClaimVerdict(
                    claim=claim,
                    verdict=verdict,
                    reasoning=self._reasoning(claim.text, evidence, verdict),
                    corrected_text=corrected_text,
                )
            )

        num_unsupported = sum(v.verdict == "unsupported" for v in verdicts)
        has_contradiction = any(v.verdict == "contradicted" for v in verdicts)

        revision_needed = has_contradiction or num_unsupported > 1

        revision_notes = ""
        if revision_needed:
            revision_notes = (
                "Revision needed: remove or rewrite unsupported/contradicted "
                "claims and keep only claims directly supported by the cited evidence."
            )

        return CriticReport(
            verdicts=verdicts,
            num_unsupported=num_unsupported,
            revision_needed=revision_needed,
            revision_notes=revision_notes,
        )

    def _iter_claims(self, draft: DraftSynthesis) -> list[Claim]:
        claims: list[Claim] = []

        for section in draft.sections:
            for raw_claim in section.get("claims", []):
                if isinstance(raw_claim, Claim):
                    claims.append(raw_claim)
                else:
                    claims.append(Claim.from_dict(raw_claim))

        return claims

    def _collect_evidence(self, claim: Claim, post_lookup: dict[str, AnalyzedPost]) -> str:
        evidence_parts = list(claim.supporting_quotes)

        for post_id in claim.supporting_post_ids:
            post = post_lookup.get(post_id)
            if post:
                evidence_parts.extend(post.evidence_quotes)

        return " ".join(evidence_parts).strip()

    def _judge_claim(self, claim_text: str, evidence: str) -> str:
        claim = claim_text.lower()
        ev = evidence.lower()

        if not claim.strip() or not ev.strip():
            return "unsupported"

        # Clear contradiction patterns.
        if "open source" in claim or "open-sourced" in claim or "model weights" in claim:
            if (
                "not publicly released" in ev
                or "not open source" in ev
                or "not released" in ev
                or "closed source" in ev
            ):
                return "contradicted"

        # Unsupported release / weights claims.
        if "open-sourced" in claim and "api access" in ev:
            return "unsupported"

        if "released all model weights" in claim and "model weights" not in ev:
            return "unsupported"

        # Overclaim / generalization patterns.
        overclaim_terms = [
            "leading",
            "best",
            "clearly",
            "dominant",
            "proves",
            "outperforms",
            "state-of-the-art",
        ]
        if any(term in claim for term in overclaim_terms):
            return "partial"

        # Simple support heuristic: enough lexical overlap or direct release wording.
        if "released" in claim and ("announced" in ev or "released" in ev):
            return "supported"

        claim_words = {w.strip(".,;:()").lower() for w in claim.split() if len(w) > 3}
        ev_words = {w.strip(".,;:()").lower() for w in ev.split() if len(w) > 3}
        overlap = claim_words & ev_words

        if len(overlap) >= 2:
            return "supported"

        return "unsupported"

    def _reasoning(self, claim_text: str, evidence: str, verdict: str) -> str:
        if verdict == "supported":
            return "The cited evidence directly supports the claim."
        if verdict == "partial":
            return "The cited evidence is related, but the claim overgeneralizes beyond what the source states."
        if verdict == "contradicted":
            return "The cited evidence states the opposite or denies a key part of the claim."
        return "The cited evidence does not support the claim."

    def _corrected_text(self, claim_text: str, verdict: str) -> str | None:
        if verdict == "supported":
            return None
        if verdict == "partial":
            return f"More cautiously: {claim_text}"
        if verdict == "contradicted":
            return "Remove this claim or rewrite it to match the cited evidence."
        return "Remove this claim unless additional supporting evidence is retrieved."