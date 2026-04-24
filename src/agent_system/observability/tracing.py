"""Observability: Langfuse tracing + local token tracking.

Every LLM call in the system is wrapped with the ``@traced`` decorator defined
here. Each call emits a Langfuse span (when credentials are present) and an
append-only JSONL line to ``TOKEN_LOG_PATH`` so we can compute budget spent at
any time without depending on a remote service.

STEP 1 scaffold: decorator + context manager stubs land in STEP 4.
"""

# TODO (STEP 4): implement @traced(agent_name), with trace_span(name), and
# current_budget() -> float. Langfuse must be optional: fall back to
# local-only JSONL if LANGFUSE_* env vars are missing.
