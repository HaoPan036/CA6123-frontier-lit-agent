"""Tests for the Analyst agent, RAG helpers, Synthesizer, and Templates.

All Gemini calls are mocked — no network access needed.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from agent_system.config import Settings
from agent_system.schemas import AnalyzedPost, Claim, DraftSynthesis, RawPost, now_iso


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        google_api_key="test-key",
        data_dir=tmp_path,
        sqlite_path=tmp_path / "agent.sqlite",
        chroma_dir=tmp_path / "chroma",
        token_log_path=tmp_path / "token_log.jsonl",
    )


SAMPLE_POST = RawPost(
    post_id="post-001",
    source="anthropic",
    url="https://example.com/test",
    title="Test Article on AI Safety",
    authors=["Alice"],
    published_at="2026-04-28T00:00:00+00:00",
    content="This article discusses alignment techniques and RLHF improvements.",
    content_type="blog",
)

GEMINI_RESPONSE = {
    "category": "safety",
    "key_claim": "New alignment technique improves RLHF by 30%.",
    "practitioner_takeaway": "Use the proposed reward model variant for better alignment.",
    "concepts_introduced": ["RLHF", "reward modeling"],
    "confidence": 0.88,
    "evidence_quotes": ["alignment techniques and RLHF improvements"],
}


# ---------------------------------------------------------------------------
# Analyst unit tests
# ---------------------------------------------------------------------------


class TestAnalyst:
    @patch("agent_system.analyst.rag.retrieve_context", return_value=[])
    @patch("agent_system.analyst.rag.build_rag_prompt", return_value="")
    def test_analyze_returns_analyzed_post(self, _mock_rag_prompt, _mock_retrieve):
        from agent_system.analyst.agent import Analyst

        analyst = Analyst.__new__(Analyst)
        analyst.settings = _make_settings(Path("/tmp"))
        analyst._client = MagicMock()

        mock_response = MagicMock()
        mock_response.text = json.dumps(GEMINI_RESPONSE)

        with patch.object(analyst, "_get_client") as mock_gc:
            mock_gc.return_value.models.generate_content.return_value = mock_response
            result = analyst.analyze(SAMPLE_POST)

        assert isinstance(result, AnalyzedPost)
        assert result.post_id == "post-001"
        assert result.category == "safety"
        assert result.key_claim == "New alignment technique improves RLHF by 30%."
        assert result.confidence == 0.88
        assert "RLHF" in result.concepts_introduced

    @patch("agent_system.analyst.rag.retrieve_context", return_value=[])
    @patch("agent_system.analyst.rag.build_rag_prompt", return_value="")
    def test_analyze_batch(self, _mock_rag_prompt, _mock_retrieve):
        from agent_system.analyst.agent import Analyst

        analyst = Analyst.__new__(Analyst)
        analyst.settings = _make_settings(Path("/tmp"))
        analyst._client = MagicMock()

        mock_response = MagicMock()
        mock_response.text = json.dumps(GEMINI_RESPONSE)

        with patch.object(analyst, "_get_client") as mock_gc:
            mock_gc.return_value.models.generate_content.return_value = mock_response
            results = analyst.analyze_batch([SAMPLE_POST, SAMPLE_POST])

        assert len(results) == 2
        assert all(isinstance(r, AnalyzedPost) for r in results)


# ---------------------------------------------------------------------------
# RAG unit tests
# ---------------------------------------------------------------------------


class TestRAG:
    def test_build_rag_prompt_empty(self):
        from agent_system.analyst.rag import build_rag_prompt

        assert build_rag_prompt([]) == ""

    def test_build_rag_prompt_with_chunks(self):
        from agent_system.analyst.rag import build_rag_prompt

        chunks = [
            {"post_id": "p1", "title": "Article 1", "content": "Some content", "category": "safety"},
            {"post_id": "p2", "title": "Article 2", "content": "More content", "category": "capability"},
        ]
        result = build_rag_prompt(chunks)
        assert "Article 1" in result
        assert "Article 2" in result
        assert "p1" in result
        assert "p2" in result

    def test_retrieve_context_returns_empty_on_gemini_failure(self, tmp_path):
        from agent_system.analyst.rag import retrieve_context

        settings = _make_settings(tmp_path)
        with patch("agent_system.analyst.rag.compute_embedding", side_effect=Exception("no API key")):
            result = retrieve_context("test query", k=3, settings=settings)
        assert result == []


# ---------------------------------------------------------------------------
# Templates unit tests
# ---------------------------------------------------------------------------


class TestTemplates:
    def _make_draft(self, synthesis_type: str = "digest") -> DraftSynthesis:
        return DraftSynthesis(
            synthesis_type=synthesis_type,
            title="Test Digest 2026-04-28",
            sections=[
                {
                    "heading": "Safety Advances",
                    "claims": [
                        Claim(
                            text="New alignment method [post-001]",
                            supporting_post_ids=["post-001"],
                            supporting_quotes=["alignment techniques"],
                        )
                    ],
                    "prose": "Significant progress in alignment research this week.",
                }
            ],
            posts_covered=["post-001"],
            generated_at=now_iso(),
        )

    def test_render_digest(self):
        from agent_system.synthesizer.templates import render_digest

        draft = self._make_draft("digest")
        md = render_digest(draft)
        assert "# Test Digest 2026-04-28" in md
        assert "## Safety Advances" in md
        assert "New alignment method [post-001]" in md
        assert "> alignment techniques" in md
        assert "Significant progress" in md

    def test_render_tracker(self):
        from agent_system.synthesizer.templates import render_tracker

        draft = self._make_draft("tracker")
        md = render_tracker(draft)
        assert "# Test Digest 2026-04-28" in md
        assert "## Safety Advances" in md
        assert "- New alignment method [post-001]" in md

    def test_render_comparison(self):
        from agent_system.synthesizer.templates import render_comparison

        draft = self._make_draft("comparison")
        md = render_comparison(draft)
        assert "| Aspect |" in md
        assert "| Analysis |" in md
        assert "post-001" in md

    def test_render_reading_plan(self):
        from agent_system.synthesizer.templates import render_reading_plan

        draft = self._make_draft("reading_plan")
        md = render_reading_plan(draft)
        assert "1. New alignment method [post-001]" in md

    def test_render_digest_handles_dict_claims(self):
        """Templates should handle claims stored as plain dicts."""

        from agent_system.synthesizer.templates import render_digest

        draft = DraftSynthesis(
            synthesis_type="digest",
            title="Dict Claims Test",
            sections=[
                {
                    "heading": "Section",
                    "claims": [
                        {"text": "Claim text", "supporting_post_ids": ["p1"], "supporting_quotes": []}
                    ],
                    "prose": "Prose.",
                }
            ],
            posts_covered=["p1"],
            generated_at=now_iso(),
        )
        md = render_digest(draft)
        assert "Claim text" in md
        assert "[p1]" in md

    def test_render_empty_sections(self):
        from agent_system.synthesizer.templates import render_digest

        draft = DraftSynthesis(
            synthesis_type="digest",
            title="Empty",
            sections=[],
            posts_covered=[],
            generated_at=now_iso(),
        )
        md = render_digest(draft)
        assert "# Empty" in md


# ---------------------------------------------------------------------------
# Synthesizer unit tests
# ---------------------------------------------------------------------------


class TestSynthesizer:
    SAMPLE_ANALYZED = AnalyzedPost(
        post_id="post-001",
        category="safety",
        key_claim="Alignment improves with RLHF.",
        practitioner_takeaway="Use RLHF for better safety.",
        ships_in_product=None,
        concepts_introduced=["RLHF"],
        relation_to_prior=[],
        confidence=0.9,
        evidence_quotes=["alignment techniques"],
    )

    SYNTHESIS_RESPONSE = {
        "title": "Weekly AI Digest (2026-04-28)",
        "sections": [
            {
                "heading": "Safety",
                "claims": [
                    {
                        "text": "RLHF alignment improved [post-001]",
                        "supporting_post_ids": ["post-001"],
                        "supporting_quotes": ["alignment techniques"],
                    }
                ],
                "prose": "Safety research made strides this week.",
            }
        ],
    }

    def _make_synthesizer(self, tmp_path):
        from agent_system.synthesizer.agent import Synthesizer

        synth = Synthesizer.__new__(Synthesizer)
        synth.settings = _make_settings(tmp_path)
        synth._client = MagicMock()
        return synth

    def test_synthesize_returns_draft(self, tmp_path):
        from agent_system.schemas import UserProfile

        synth = self._make_synthesizer(tmp_path)
        profile = UserProfile(
            user_id="u1", interests=["safety"], role_target="Researcher", seniority="mid"
        )

        mock_response = MagicMock()
        mock_response.text = json.dumps(self.SYNTHESIS_RESPONSE)

        with patch.object(synth, "_get_client") as mock_gc:
            mock_gc.return_value.models.generate_content.return_value = mock_response
            draft = synth.synthesize([self.SAMPLE_ANALYZED], profile, "digest")

        assert isinstance(draft, DraftSynthesis)
        assert draft.synthesis_type == "digest"
        assert draft.title == "Weekly AI Digest (2026-04-28)"
        assert len(draft.sections) == 1
        assert isinstance(draft.sections[0]["claims"][0], Claim)
        assert draft.posts_covered == ["post-001"]

    def test_synthesize_invalid_type_defaults_to_digest(self, tmp_path):
        from agent_system.schemas import UserProfile

        synth = self._make_synthesizer(tmp_path)
        profile = UserProfile(
            user_id="u1", interests=["safety"], role_target="Researcher", seniority="mid"
        )

        mock_response = MagicMock()
        mock_response.text = json.dumps(self.SYNTHESIS_RESPONSE)

        with patch.object(synth, "_get_client") as mock_gc:
            mock_gc.return_value.models.generate_content.return_value = mock_response
            draft = synth.synthesize([self.SAMPLE_ANALYZED], profile, "unknown_type")

        assert draft.synthesis_type == "digest"

    def test_revise_returns_revised_draft(self, tmp_path):
        synth = self._make_synthesizer(tmp_path)

        original = DraftSynthesis(
            synthesis_type="digest",
            title="Original",
            sections=[],
            posts_covered=["post-001"],
            generated_at=now_iso(),
        )

        revised_response = {
            "title": "Revised Digest",
            "sections": [
                {
                    "heading": "Fixed Section",
                    "claims": [
                        {
                            "text": "Corrected claim [post-001]",
                            "supporting_post_ids": ["post-001"],
                            "supporting_quotes": ["evidence"],
                        }
                    ],
                    "prose": "Fixed prose.",
                }
            ],
        }
        mock_response = MagicMock()
        mock_response.text = json.dumps(revised_response)

        with patch.object(synth, "_get_client") as mock_gc:
            mock_gc.return_value.models.generate_content.return_value = mock_response
            revised = synth.revise(original, "Fix the claim.")

        assert revised.title == "Revised Digest"
        assert len(revised.sections) == 1
        assert revised.posts_covered == ["post-001"]
