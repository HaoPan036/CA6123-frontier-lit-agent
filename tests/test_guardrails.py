"""Guardrail-stub tests (STEP 5 acceptance).

Real logic is owned by Member 4. These tests pin the *contract*:
``run_guardrails`` must return safe=True for harmless input at every
stage, and must return a sanitized_text on input/output stages so the
Orchestrator picks up the (currently identity) sanitized version.
"""

from __future__ import annotations

from agent_system.guardrails import GuardrailResult, run_guardrails


def test_input_stage_returns_safe_with_sanitized():
    result = run_guardrails("hello world", "input")
    assert result.safe is True
    assert result.sanitized_text == "hello world"


def test_content_stage_returns_safe():
    result = run_guardrails("the quick brown fox", "content")
    assert result.safe is True


def test_output_stage_returns_safe_with_sanitized():
    result = run_guardrails("a synthesis", "output")
    assert result.safe is True
    assert result.sanitized_text == "a synthesis"


def test_unknown_stage_rejected():
    result = run_guardrails("x", "wat")  # type: ignore[arg-type]
    assert result.safe is False
    assert "wat" in result.reason


def test_guardrail_result_dataclass():
    r = GuardrailResult(safe=True, sanitized_text="x")
    assert r.safe is True
    assert r.reason == ""
