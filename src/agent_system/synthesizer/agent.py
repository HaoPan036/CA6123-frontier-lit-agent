"""Synthesizer agent — multi-article synthesis with Gemini.

Takes a list of :class:`AnalyzedPost` records plus a :class:`UserProfile`
and produces a :class:`DraftSynthesis` in one of four intents:
digest, tracker, comparison, or reading_plan.

Each intent has its own prompt template (``prompts/synthesizer_<type>.md``).
The ``revise`` method accepts Critic notes and re-generates the draft.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from agent_system.config import Settings, get_settings
from agent_system.prompts import load_prompt
from agent_system.schemas import (
    AnalyzedPost,
    Claim,
    DraftSynthesis,
    UserProfile,
    now_iso,
)


def _format_posts(posts: list[AnalyzedPost]) -> str:
    """Serialize analyzed posts into a prompt-friendly text block."""

    parts: list[str] = []
    for p in posts:
        parts.append(
            f"- [{p.post_id}] Category: {p.category}\n"
            f"  Key claim: {p.key_claim}\n"
            f"  Takeaway: {p.practitioner_takeaway}\n"
            f"  Concepts: {', '.join(p.concepts_introduced)}\n"
            f"  Evidence: {'; '.join(p.evidence_quotes[:2])}"
        )
    return "\n".join(parts)


def _format_profile(profile: UserProfile) -> str:
    return (
        f"Role: {profile.role_target}, Seniority: {profile.seniority}, "
        f"Interests: {', '.join(profile.interests)}"
    )


class Synthesizer:
    """Gemini-backed Synthesizer that produces multi-article summaries."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings if settings is not None else get_settings()
        self._client: Any = None

    # ------------------------------------------------------------------
    # Lazy Gemini client
    # ------------------------------------------------------------------

    def _get_client(self) -> Any:
        if self._client is None:
            from google.genai import Client

            self._client = Client()
        return self._client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def synthesize(
        self,
        posts: list[AnalyzedPost],
        profile: UserProfile,
        synthesis_type: str,
    ) -> DraftSynthesis:
        """Produce a draft synthesis from analyzed articles."""

        valid_types = {"digest", "tracker", "comparison", "reading_plan"}
        if synthesis_type not in valid_types:
            synthesis_type = "digest"

        posts_text = _format_posts(posts)
        profile_text = _format_profile(profile)

        now = datetime.now(timezone.utc)
        window_days = 7
        window_start = now - timedelta(days=window_days)
        date_range = f"{window_start.date().isoformat()} to {now.date().isoformat()}"

        template_vars: dict[str, str] = {
            "analyzed_posts": posts_text,
            "user_profile": profile_text,
            "date_range": date_range,
            "concept": profile.interests[0] if profile.interests else "AI",
            "labs": ", ".join(sorted({p.category for p in posts})),
            "timeline_window": date_range,
            "learning_goal": ", ".join(profile.interests),
            "already_read_ids": ", ".join(profile.reading_history[:10]),
        }

        prompt = load_prompt(f"synthesizer_{synthesis_type}", **template_vars)
        result = self._call_gemini(prompt)

        sections: list[dict] = []
        for sec in result.get("sections", []):
            claims = [
                Claim(
                    text=c.get("text", ""),
                    supporting_post_ids=c.get("supporting_post_ids", []),
                    supporting_quotes=c.get("supporting_quotes", []),
                )
                for c in sec.get("claims", [])
            ]
            sections.append(
                {
                    "heading": sec.get("heading", ""),
                    "claims": claims,
                    "prose": sec.get("prose", ""),
                }
            )

        post_ids = [p.post_id for p in posts]
        return DraftSynthesis(
            synthesis_type=synthesis_type,
            title=result.get("title", f"Synthesis ({synthesis_type})"),
            sections=sections,
            posts_covered=post_ids,
            generated_at=now_iso(),
        )

    def revise(
        self, draft: DraftSynthesis, critic_notes: str
    ) -> DraftSynthesis:
        """Apply Critic's revision notes and re-generate the draft."""

        from agent_system.synthesizer.templates import render_digest

        rendered = render_digest(draft)
        prompt = (
            "You are revising a research synthesis based on reviewer feedback.\n\n"
            f"Current synthesis:\n{rendered}\n\n"
            f"Reviewer feedback:\n{critic_notes}\n\n"
            "Produce a corrected version as JSON. Output ONLY valid JSON:\n"
            '{"title": "<revised title>", '
            '"sections": [{"heading": "<section heading>", '
            '"claims": [{"text": "<revised claim with citation [post-id]>", '
            '"supporting_post_ids": ["<post-id>"], '
            '"supporting_quotes": ["<quote>"]}], '
            '"prose": "<revised prose>"}]}'
        )
        result = self._call_gemini(prompt)

        sections: list[dict] = []
        for sec in result.get("sections", []):
            claims = [
                Claim(
                    text=c.get("text", ""),
                    supporting_post_ids=c.get("supporting_post_ids", []),
                    supporting_quotes=c.get("supporting_quotes", []),
                )
                for c in sec.get("claims", [])
            ]
            sections.append(
                {
                    "heading": sec.get("heading", ""),
                    "claims": claims,
                    "prose": sec.get("prose", ""),
                }
            )

        return DraftSynthesis(
            synthesis_type=draft.synthesis_type,
            title=result.get("title", f"{draft.title} (revised)"),
            sections=sections if sections else draft.sections,
            posts_covered=draft.posts_covered,
            generated_at=now_iso(),
        )

    # ------------------------------------------------------------------
    # Gemini invocation
    # ------------------------------------------------------------------

    def _call_gemini(self, prompt: str) -> dict[str, Any]:
        """Call Gemini Pro with JSON response mode and return parsed dict."""

        from google.genai import types as genai_types

        client = self._get_client()
        response = client.models.generate_content(
            model=self.settings.model_pro,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3,
            ),
        )
        return json.loads(response.text)
