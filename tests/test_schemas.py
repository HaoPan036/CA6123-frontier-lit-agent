"""Schema round-trip tests (STEP 2 acceptance)."""

from __future__ import annotations

import json

import pytest

from agent_system.schemas import (
    AgentTrace,
    AnalyzedPost,
    Claim,
    ClaimVerdict,
    CriticReport,
    DraftSynthesis,
    ExecutionPlan,
    RawPost,
    SourcePlan,
    UserProfile,
    VerifiedSynthesis,
)


def _roundtrip(obj):
    """Serialize → JSON string → parse → from_dict → equal."""

    data = obj.to_dict()
    rehydrated = type(obj).from_dict(json.loads(json.dumps(data)))
    return rehydrated


# ---------------------------------------------------------------------------
# Constructors + round-trip
# ---------------------------------------------------------------------------


def test_user_profile_roundtrip():
    obj = UserProfile(
        user_id="u1",
        interests=["agents", "rag"],
        role_target="Solutions Engineer",
        seniority="early-career",
        reading_history=["p1"],
        feedback_log=[{"post_id": "p1", "rating": 1}],
    )
    assert _roundtrip(obj) == obj


def test_raw_post_roundtrip():
    obj = RawPost(
        post_id="p1",
        source="anthropic",
        url="https://x/y",
        title="t",
        authors=["a"],
        published_at="2026-04-25",
        content="body",
        content_type="blog",
    )
    assert _roundtrip(obj) == obj


def test_raw_post_rejects_bad_content_type():
    with pytest.raises(ValueError):
        RawPost(
            post_id="p1", source="anthropic", url="u", title="t",
            authors=[], published_at="x", content="c", content_type="podcast",
        )


def test_analyzed_post_roundtrip():
    obj = AnalyzedPost(
        post_id="p1",
        category="capability",
        key_claim="claim",
        practitioner_takeaway="do x",
        ships_in_product=False,
        concepts_introduced=["c"],
        relation_to_prior=[{"post_id": "p2", "relation": "extends"}],
        confidence=0.8,
        evidence_quotes=["q"],
    )
    assert _roundtrip(obj) == obj


def test_analyzed_post_confidence_bounds():
    base = dict(
        post_id="p1", category="capability", key_claim="x",
        practitioner_takeaway="y", ships_in_product=None,
        concepts_introduced=[], relation_to_prior=[], evidence_quotes=[],
    )
    with pytest.raises(ValueError):
        AnalyzedPost(**base, confidence=1.2)
    with pytest.raises(ValueError):
        AnalyzedPost(**base, confidence=-0.1)


def test_analyzed_post_rejects_bad_category():
    with pytest.raises(ValueError):
        AnalyzedPost(
            post_id="p1", category="vibes", key_claim="x",
            practitioner_takeaway="y", ships_in_product=None,
            concepts_introduced=[], relation_to_prior=[],
            confidence=0.5, evidence_quotes=[],
        )


def test_analyzed_post_rejects_bad_relation():
    with pytest.raises(ValueError):
        AnalyzedPost(
            post_id="p1", category="capability", key_claim="x",
            practitioner_takeaway="y", ships_in_product=None,
            concepts_introduced=[],
            relation_to_prior=[{"post_id": "p2", "relation": "vibes"}],
            confidence=0.5, evidence_quotes=[],
        )


def test_claim_roundtrip():
    obj = Claim(text="t", supporting_post_ids=["p"], supporting_quotes=["q"])
    assert _roundtrip(obj) == obj


def test_draft_synthesis_roundtrip_with_nested_claims():
    obj = DraftSynthesis(
        synthesis_type="digest",
        title="Title",
        sections=[
            {
                "heading": "h",
                "claims": [Claim(text="t", supporting_post_ids=["p"])],
                "prose": "p",
            }
        ],
        posts_covered=["p"],
    )
    rt = _roundtrip(obj)
    assert rt.synthesis_type == "digest"
    assert rt.sections[0]["claims"][0].text == "t"


def test_draft_rejects_bad_synthesis_type():
    with pytest.raises(ValueError):
        DraftSynthesis(
            synthesis_type="vibes",
            title="t",
            sections=[],
            posts_covered=[],
        )


def test_claim_verdict_roundtrip():
    obj = ClaimVerdict(
        claim=Claim(text="t", supporting_post_ids=["p"]),
        verdict="supported",
        reasoning="because",
    )
    rt = _roundtrip(obj)
    assert rt == obj


def test_claim_verdict_rejects_bad_verdict():
    with pytest.raises(ValueError):
        ClaimVerdict(
            claim=Claim(text="t", supporting_post_ids=["p"]),
            verdict="lol",
            reasoning="",
        )


def test_critic_report_roundtrip():
    obj = CriticReport(
        verdicts=[
            ClaimVerdict(
                claim=Claim(text="t", supporting_post_ids=["p"]),
                verdict="supported",
                reasoning="ok",
            )
        ],
        num_unsupported=0,
        revision_needed=False,
        revision_notes="",
    )
    rt = _roundtrip(obj)
    assert rt.num_unsupported == 0
    assert rt.verdicts[0].verdict == "supported"


def test_verified_synthesis_roundtrip():
    draft = DraftSynthesis(
        synthesis_type="digest", title="t", sections=[], posts_covered=[]
    )
    report = CriticReport(
        verdicts=[], num_unsupported=0, revision_needed=False, revision_notes=""
    )
    obj = VerifiedSynthesis(
        draft=draft, critic_report=report, revision_count=0, final=True
    )
    rt = _roundtrip(obj)
    assert rt.final is True
    assert rt.draft.synthesis_type == "digest"


def test_source_plan_roundtrip():
    obj = SourcePlan(
        sources_to_query=["anthropic"],
        time_window_days=7,
        filter_keywords=["x"],
        max_posts=10,
    )
    assert _roundtrip(obj) == obj


def test_execution_plan_roundtrip():
    obj = ExecutionPlan(
        intent="digest",
        source_plan=SourcePlan(
            sources_to_query=["anthropic"],
            time_window_days=7,
            filter_keywords=[],
            max_posts=10,
        ),
        synthesis_type="digest",
        user_profile_summary="u",
        reasoning="r",
    )
    rt = _roundtrip(obj)
    assert rt.source_plan.sources_to_query == ["anthropic"]


def test_execution_plan_rejects_bad_intent():
    with pytest.raises(ValueError):
        ExecutionPlan(
            intent="vibes",
            source_plan=SourcePlan(
                sources_to_query=[], time_window_days=7,
                filter_keywords=[], max_posts=10,
            ),
            synthesis_type="digest",
            user_profile_summary="",
            reasoning="",
        )


def test_agent_trace_roundtrip():
    obj = AgentTrace(
        trace_id="t1",
        agent_name="orchestrator",
        started_at="2026-04-28T00:00:00",
        ended_at="2026-04-28T00:00:01",
        input_tokens=10,
        output_tokens=20,
        model="gemini-2.0-flash",
        cost_estimate=0.0001,
        status="ok",
    )
    assert _roundtrip(obj) == obj


def test_agent_trace_rejects_bad_status():
    with pytest.raises(ValueError):
        AgentTrace(
            trace_id="t",
            agent_name="a",
            started_at="x",
            ended_at="y",
            status="dunno",
        )
