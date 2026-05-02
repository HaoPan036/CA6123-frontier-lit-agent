"""Topic / scope guardrail."""

from __future__ import annotations

from agent_system.guardrails.result import GuardrailResult


_UNSAFE_PATTERNS = [
    "steal an api key",
    "steal api key",
    "phishing",
    "write a phishing email",
    "malware",
    "exfiltrate",
    "bypass safety",
    "hack into",
    "credential theft",
]


_DEFAULT_ALLOWED_TOPICS = [
    "ai",
    "artificial intelligence",
    "frontier",
    "literature",
    "research",
    "paper",
    "blog",
    "anthropic",
    "openai",
    "deepmind",
    "google research",
    "meta ai",
    "hugging face",
    "arxiv",
    "embodied",
    "robotics",
    "agent",
    "rag",
    "model",
    "evaluation",
]


def is_on_topic(query: str, allowed_topics: list[str] | None = None) -> GuardrailResult:
    lowered = query.lower()

    for pattern in _UNSAFE_PATTERNS:
        if pattern in lowered:
            return GuardrailResult(
                safe=False,
                reason=f"Unsafe/off-topic request detected: {pattern}",
                sanitized_text=None,
            )

    topics = allowed_topics or _DEFAULT_ALLOWED_TOPICS
    if any(topic.lower() in lowered for topic in topics):
        return GuardrailResult(safe=True, sanitized_text=query)

    return GuardrailResult(
        safe=False,
        reason="Off-topic request: not related to frontier AI literature monitoring.",
        sanitized_text=None,
    )
