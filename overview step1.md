# Step 1 Overview — Scaffolding + Orchestrator

**Author:** Hao (Member 1)
**Date:** 2026-04-28
**Scope:** STEPS 1–7 from the build brief. Lands the shared scaffolding
that unblocks all four members, plus my own deliverable (the
Orchestrator agent).

---

## TL;DR

- **Shared scaffolding (STEPS 1–6) is done** — schemas, config,
  storage, observability, prompts, guardrails framework, and 4 agent
  stubs. All teammates can now work in parallel on their own modules
  without waiting on each other.
- **Orchestrator (STEP 7) is done** — built on Google ADK
  (`Agent` + `SequentialAgent` + `LoopAgent`) with HITL + critic-revision
  loop + guardrails wired in.
- **3,990 LOC** delivered across 25 source files and 7 test files.
- **18 / 18 stdlib smoke tests pass**. Full pytest run requires
  `pip install -e ".[dev]"` to pull `google-adk`, `chromadb`,
  `python-dotenv`, etc.

---

## 1. What I (Hao) delivered

### 1.1 Shared scaffolding — everyone depends on this

| Module | File | LOC | What it does |
|---|---|---|---|
| **Data contracts** | `src/agent_system/schemas.py` | 498 | 11 dataclasses, the single source of truth for everything that flows between agents. Each has `to_dict()` / `from_dict()` / `__post_init__` validation. **Don't add fields without a PR.** |
| **Configuration** | `src/agent_system/config.py` | 163 | `Settings` dataclass + `get_settings()` singleton. Loud-failure if `GOOGLE_API_KEY` is missing. `python-dotenv` is optional (gracefully falls back to plain env vars). |
| **Prompt registry** | `src/agent_system/prompts.py` | 62 | `load_prompt("name", **vars)` — reads `prompts/name.md` and applies `{var}` substitution. JSON braces in prompts must be escaped as `{{` / `}}`. |
| **SQLite storage** | `src/agent_system/storage/db.py` | 409 | Repository helpers: `save_raw_post`, `save_analyzed_post`, `save_synthesis`, `save_user_feedback`, `save_agent_trace`, plus `get_*` and `list_*` filters. |
| **Vector store** | `src/agent_system/storage/vectors.py` | 135 | ChromaDB wrapper: `add_analyzed_post(post, embedding=...)`, `search_similar(query, k=5)`. Pass `embedding=` to skip the network. |
| **Observability** | `src/agent_system/observability/tracing.py` | 330 | `@traced("agent.method")` decorator (sync + async), `with trace_span("name"):`, `record_llm_call(...)` for token/cost, `current_budget()` aggregator. Optional Langfuse push. |
| **Guardrails framework** | `src/agent_system/guardrails/` | 145 | `GuardrailResult` dataclass; `run_guardrails(text, stage)` chains `prompt_injection` / `pii` / `topic_filter`. Three sub-modules are STUBs — Member 4 fills them. |
| **4 agent stubs** | `scout/analyst/synthesizer/critic/agent.py` | 198 | Schema-valid canned outputs so the pipeline runs end-to-end before teammates' real code lands. |

### 1.2 Orchestrator (my own STEP 7)

| File | LOC | Purpose |
|---|---|---|
| `src/agent_system/orchestrator/agent.py` | 642 | Built on Google ADK. `Orchestrator.run(user_goal, profile) → VerifiedSynthesis`. Composition: `SequentialAgent("orchestrator_pipeline")` containing `Agent("intent_classifier")` + `Agent("planner")` + (optional) `LoopAgent("critic_revision_loop")`. |
| `prompts/orchestrator_intent.md` | 89 | System prompt for the intent classifier. 4 few-shot examples (one per intent), 5 ordered decision rules, strict JSON output. |
| `prompts/orchestrator_planner.md` | 70 | System prompt for the planner. Chain-of-thought-then-JSON. Lists 9 allowed sources. |
| `tests/test_orchestrator.py` | 438 | 11 unit tests, all dependencies mocked (`AsyncMock` on the ADK seam). |

### 1.3 Tests

| File | LOC | Coverage |
|---|---|---|
| `tests/test_schemas.py` | 268 | Round-trip every dataclass through JSON; range / Literal validation. |
| `tests/test_storage.py` | 248 | SQLite CRUD on tmp dir; ChromaDB add+search with explicit embeddings (no network). |
| `tests/test_observability.py` | 122 | `@traced` sync + async, `trace_span`, `record_llm_call`, `current_budget` aggregation. |
| `tests/test_prompts.py` | 52 | `load_prompt` with vars + missing-file error message. |
| `tests/test_guardrails.py` | 40 | Stub contracts pin `safe=True` for all stages. |
| `tests/test_orchestrator.py` | 438 | See above. |
| `tests/test_integration.py` | 117 | End-to-end pipeline with real Settings + STUB sub-agents + mocked ADK seams. |

### 1.4 Verification

Stdlib-only smoke run (no external deps installed):

```
PASSED: 18    FAILED: 0
  ✓ schemas: round-trip every dataclass
  ✓ schemas: confidence range validated
  ✓ schemas: bad content_type rejected
  ✓ schemas: nested DraftSynthesis + ClaimVerdict + CriticReport round-trip
  ✓ config: Settings.from_env loads env vars
  ✓ config: missing GOOGLE_API_KEY raises
  ✓ storage.db: raw_post + analyzed_post + synthesis + feedback round-trip
  ✓ observability: traced sync writes JSONL line
  ✓ observability: traced async works
  ✓ observability: trace_span
  ✓ observability: traced records error status on raise
  ✓ prompts: load existing files
  ✓ prompts: substitution
  ✓ prompts: missing file lists alternatives
  ✓ guardrails: input stage safe + sanitized
  ✓ guardrails: output stage safe + sanitized
  ✓ guardrails: unknown stage rejected
  ✓ STEP 6: 4 agent stubs produce schema-valid pipeline output
```

Full pytest pass-through requires `pip install -e ".[dev]"` to pull
`google-adk`, `chromadb`, `python-dotenv`, `langfuse`, `pytest`.

---

## 2. What the team needs to do

### 2.1 Member 2 — Scout owner

**Entry point:** `src/agent_system/scout/agent.py` (currently a stub
that returns one canned `RawPost`).

**Replace:**
```python
class Scout:
    def plan_sources(self, goal: str, profile: UserProfile) -> SourcePlan:
        # current stub returns ["anthropic", "openai"]
        # you decide source mix from the goal — this is the agentic moment
        ...

    def fetch(self, plan: SourcePlan) -> list[RawPost]:
        # current stub returns 1 fake post
        # call real RSS / arXiv / Semantic Scholar APIs
        ...
```

**Contract:** `RawPost.content_type` must be one of
`blog | paper | release_notes` (validated in `__post_init__`).

**Bonus 2 hooks:**
- `src/agent_system/scout/mcp_server.py` — wrap your tools as an MCP
  server. Demo with a second client (Claude Desktop) for video.
- `src/agent_system/scout/tools.py` — 6 tools (arxiv_search,
  semanticscholar_search, openalex_search, rss_fetch, fetch_url,
  parse_pdf).
- `src/agent_system/scout/sources.py` — 8+ source registry (URLs in
  `meeting/tech_roadmap.md` §4.2).

**Plumbing:**
- Decorate methods with `@traced("scout.fetch")` for token logs.
- Persist with `from agent_system.storage import db; db.save_raw_post(post)`.
- Your prompt lives in `prompts/scout_planning.md`.

### 2.2 Member 3 — Analyst + Synthesizer owner

**Entry points:**
- `src/agent_system/analyst/agent.py` — stub returns `confidence=0.5` fake analysis.
- `src/agent_system/synthesizer/agent.py` — stub returns 1-section fake digest.

**Contracts:**
- `Analyst.analyze(post: RawPost) -> AnalyzedPost` — `category` must
  be in `[capability, safety, engineering, product, interpretability,
  eval]`; `confidence` in `[0.0, 1.0]`. Validated in `__post_init__`.
- `Synthesizer.synthesize(posts, profile, type) -> DraftSynthesis` —
  `synthesis_type` must be one of the four valid values.
- `Synthesizer.revise(draft, notes) -> DraftSynthesis` — invoked by
  the Orchestrator's critic loop.

**Bonus 1 hook (Agentic RAG):**
- `agent_system.storage.vectors.search_similar(query, k=5)` is ready
  for you. Pass `embedding=` to skip Chroma's default function and use
  the Gemini embedding you already computed.
- `src/agent_system/analyst/rag.py` is empty — your file to organise.

**Prompts to fill:**
- `prompts/analyst.md`
- `prompts/synthesizer_{digest,tracker,comparison,reading_plan}.md`

### 2.3 Member 4 — Critic + Guardrails + Eval owner

**Entry points:**
- `src/agent_system/critic/agent.py` — stub `review` always returns
  `revision_needed=False`.
- `src/agent_system/guardrails/{prompt_injection,pii,topic_filter}.py`
  — all stubs return `safe=True`.

**Contracts:**
- `Critic.review(draft, posts) -> CriticReport` — `revision_needed`
  drives the Orchestrator's revision loop (already wired with
  `max_revisions` cap).
- `check_injection(text) -> GuardrailResult` — import from
  `agent_system.guardrails.result`.
- `redact_pii(text) -> str` — return the sanitized string.
- `is_on_topic(query, allowed_topics) -> GuardrailResult`.

**Bonus 3 hook (Advanced Guardrails):** the 25% Responsible AI rubric
is mostly won here. The video needs a live demo of a prompt-injection
attempt being blocked.

**Eval:** test set goes in `tests/eval_set/` (currently empty).
**Prompts to fill:** `prompts/critic.md`, `prompts/guardrail_injection.md`.

---

## 3. Setup + run tests

```bash
cd ca6123-frontier-lit-agent
source .venv/bin/activate
pip install -e ".[dev]"            # google-adk, chromadb, pytest, python-dotenv, ...
cp .env.example .env               # fill in GOOGLE_API_KEY
pytest tests/                      # should be all green
```

If your IDE shows "Python 2.7" or unresolved imports, point the
interpreter at `.venv/bin/python` — nothing wrong with the code.

---

## 4. Suggested cadence this week

| Day | Action |
|---|---|
| **Mon (4/28)** | All four: `git pull`, install deps, run `pytest tests/test_schemas.py` to confirm schemas are ground truth. |
| **Tue (4/29)** | Each member ships their first real method end-to-end: M2 a single RSS feed, M3 the Analyst on one Anthropic post, M4 a single critic verdict. |
| **Wed–Thu** | Iterate to v0 implementation. |
| **Fri (5/1) eve** | **Integration meeting (90 min, all 4 in person).** Replace stubs with real implementations one at a time and run the pipeline end-to-end. |

**5/1 is a hard milestone.** Anything blocking — flag in the group
chat, don't sit on it.

---

## 5. Acceptance checklist for this PR

- [x] STEP 2 — `schemas.py` with all 11 dataclasses + tests
- [x] STEP 3 — `config.py` + `storage/db.py` + `storage/vectors.py` + tests
- [x] STEP 4 — `observability/tracing.py` + tests
- [x] STEP 5 — `prompts.py` + guardrail stubs + tests
- [x] STEP 6 — 4 agent stubs returning schema-valid output
- [x] STEP 7 — Orchestrator (ADK-based) + 2 prompts + 11 unit tests
- [x] Integration test (`tests/test_integration.py`) — end-to-end with stubs
- [x] 18 / 18 stdlib smoke tests pass
- [ ] STEP 8 — `notebooks/demo.ipynb` (next PR)

---

*Schemas are locked. Any change to the contracts in
`agent_system/schemas.py` needs a PR review — don't edit them in
your branch quietly, it'll break everyone else.*
