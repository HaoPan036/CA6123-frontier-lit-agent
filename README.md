# CA6123 — Frontier Literature Agent

Agentic AI system that monitors frontier AI-lab publications (Anthropic, OpenAI,
DeepMind, Google Research, Meta AI, Hugging Face, arXiv) and produces
personalized synthesis: weekly digests, cross-lab concept trackers, and reading
plans tailored to user interests.

> **Status:** this repo is a scaffold; agent logic comes in later steps. What is
> here right now is the directory tree, interface stubs, empty prompt files,
> and a hello-world notebook to prove local + Colab setup works.

## Team & Agents

- **Orchestrator** — intent classification, routing, assembly
- **Scout** — multi-source retrieval, MCP server
- **Analyst + Synthesizer** — structured extraction, synthesis with RAG
- **Critic + Guardrails + Evaluation** — hallucination checks, prompt-injection
  filtering, PII redaction, eval harness

## Stack

- Python 3.11
- Google ADK + Gemini (models: `gemini-2.0-flash`, `gemini-2.5-pro`)
- ChromaDB (vector store)
- SQLite (state)
- Langfuse (observability)

## Repository Layout

```
ca6123-frontier-lit-agent/
├── src/agent_system/       # Importable package
│   ├── schemas.py          # Dataclass interface contracts
│   ├── config.py           # Settings, model names, paths
│   ├── orchestrator/       # Intent routing & assembly
│   ├── scout/              # Retrieval + MCP
│   ├── analyst/            # Structured extraction + RAG
│   ├── synthesizer/        # Output generation
│   ├── critic/             # Hallucination / quality checks
│   ├── guardrails/         # Injection filter, PII, topic filter
│   ├── observability/      # Langfuse + token tracking
│   └── storage/            # SQLite + ChromaDB layers
├── prompts/                # Plain-text prompt registry (edit without touching code)
├── tests/                  # Unit + integration + eval set
├── notebooks/              # Colab-friendly demos & eval runner
├── scripts/                # CLI entrypoints, Colab setup
└── data/                   # Gitignored: SQLite DB + ChromaDB store
```

## Setup — Local

Prerequisite: Python 3.11.

### Option A — `uv` (recommended)

```bash
uv venv --python 3.11
source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env   # then fill in real API keys
```

### Option B — `pip`

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env   # then fill in real API keys
```

Sanity check:

```bash
pytest tests/
jupyter notebook notebooks/demo.ipynb
```

## Setup — Colab

Open `notebooks/demo.ipynb` directly in Colab. The first cell calls
`scripts/setup_colab.py`, which clones the repo (if needed) and installs the
package. You will be prompted to paste your API keys into a Colab form.

One-line launcher in a new Colab notebook:

```python
!git clone https://github.com/<org>/ca6123-frontier-lit-agent.git
%cd ca6123-frontier-lit-agent
!pip install -e .
```

## Environment Variables

See `.env.example` for the full list. Required: `GOOGLE_API_KEY`. Optional but
recommended: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`.

## Running Tests

```bash
pytest tests/                      # all tests
pytest tests/test_schemas.py -v    # single file
```

The scaffold ships with empty test modules; each one is filled in as the
matching STEP in the architecture brief lands.

## Contributing

Per-member feature branches, one PR per STEP, prompts are edited in
`prompts/*.md` (no Python changes needed for prompt edits). See
`CONTRIBUTING.md` (added in STEP 9).

## Acknowledgement

Course: CA6123 — Agentic AI and Applications, NTU. AI-assisted scaffolding
(Claude Code) was used for boilerplate; acknowledged in final slides.
