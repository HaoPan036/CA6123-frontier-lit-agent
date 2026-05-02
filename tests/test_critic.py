from agent_system.critic.agent import Critic
from agent_system.config import Settings
from agent_system.schemas import AnalyzedPost, Claim, DraftSynthesis


def make_critic() -> Critic:
    return Critic(Settings(google_api_key="test-key"))


def make_post(post_id: str, quote: str) -> AnalyzedPost:
    return AnalyzedPost(
        post_id=post_id,
        category="capability",
        key_claim=quote,
        practitioner_takeaway="Test takeaway.",
        ships_in_product=None,
        concepts_introduced=[],
        relation_to_prior=[],
        confidence=0.9,
        evidence_quotes=[quote],
    )


def make_draft(claim: Claim) -> DraftSynthesis:
    return DraftSynthesis(
        synthesis_type="digest",
        title="Test Digest",
        sections=[
            {
                "heading": "Test Section",
                "claims": [claim],
                "prose": claim.text,
            }
        ],
        posts_covered=claim.supporting_post_ids,
    )


def test_supported_claim():
    critic = make_critic()
    claim = Claim(
        text="Anthropic released Claude 3.5 Sonnet.",
        supporting_post_ids=["p1"],
        supporting_quotes=["Anthropic announced Claude 3.5 Sonnet."],
    )
    report = critic.review(make_draft(claim), [make_post("p1", claim.supporting_quotes[0])])

    assert report.verdicts[0].verdict == "supported"
    assert report.revision_needed is False


def test_partial_claim():
    critic = make_critic()
    claim = Claim(
        text="DeepMind is leading embodied intelligence research.",
        supporting_post_ids=["p1"],
        supporting_quotes=["DeepMind released a new robotics benchmark."],
    )
    report = critic.review(make_draft(claim), [make_post("p1", claim.supporting_quotes[0])])

    assert report.verdicts[0].verdict == "partial"


def test_unsupported_claim():
    critic = make_critic()
    claim = Claim(
        text="OpenAI open-sourced the model.",
        supporting_post_ids=["p1"],
        supporting_quotes=["OpenAI announced API access to the model."],
    )
    report = critic.review(make_draft(claim), [make_post("p1", claim.supporting_quotes[0])])

    assert report.verdicts[0].verdict == "unsupported"


def test_contradicted_claim_triggers_revision():
    critic = make_critic()
    claim = Claim(
        text="The model is open source.",
        supporting_post_ids=["p1"],
        supporting_quotes=["The model weights are not publicly released."],
    )
    report = critic.review(make_draft(claim), [make_post("p1", claim.supporting_quotes[0])])

    assert report.verdicts[0].verdict == "contradicted"
    assert report.revision_needed is True


def test_more_than_one_unsupported_triggers_revision():
    critic = make_critic()
    claim1 = Claim(
        text="OpenAI open-sourced the model.",
        supporting_post_ids=["p1"],
        supporting_quotes=["OpenAI announced API access to the model."],
    )
    claim2 = Claim(
        text="Anthropic released all model weights.",
        supporting_post_ids=["p2"],
        supporting_quotes=["Anthropic described model capabilities in a blog post."],
    )
    draft = DraftSynthesis(
        synthesis_type="digest",
        title="Test Digest",
        sections=[
            {
                "heading": "Test Section",
                "claims": [claim1, claim2],
                "prose": "Test prose.",
            }
        ],
        posts_covered=["p1", "p2"],
    )

    report = critic.review(
        draft,
        [
            make_post("p1", claim1.supporting_quotes[0]),
            make_post("p2", claim2.supporting_quotes[0]),
        ],
    )

    assert report.num_unsupported == 2
    assert report.revision_needed is True


from agent_system.critic.source_trust import score_source


def test_official_lab_source_high_trust():
    result = score_source(
        source="Anthropic",
        url="https://www.anthropic.com/news/example",
        published_at="2026-05-01",
        content_type="blog",
    )

    assert result.score == 5
    assert "official" in result.reason.lower()


def test_arxiv_source_mid_high_trust():
    result = score_source(
        source="arXiv",
        url="https://arxiv.org/abs/1234.5678",
        published_at="2026-05-01",
        content_type="paper",
    )

    assert result.score >= 4


def test_missing_metadata_lowers_trust():
    result = score_source(
        source="Unknown newsletter",
        url="",
        published_at="",
        content_type="blog",
    )

    assert result.score <= 2