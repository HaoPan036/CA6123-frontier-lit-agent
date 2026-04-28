# CA6123 Group Project — Kickoff Meeting

**Date:** _____________ **Time:** _____________ **Duration:** 60 min
**Attendees:** Hao (lead), _______, _______, _______
**Scribe (takes notes inline in this doc):** _____________

> **How to use this doc:** Hao fills in the pre-filled sections before the meeting. During the call, we fill the blanks, mark decisions, and assign tasks. This doc is the source of truth when the call ends — if it's not in here, it didn't happen.

---

## Agenda

| Time | Item | Owner |
|------|------|-------|
| 0–5 | Framing | Hao |
| 5–15 | Direction confirmation / objections | All |
| 15–25 | Role claims | All |
| 25–40 | Three technical decisions | All |
| 40–50 | MVP scoping | All |
| 50–60 | Week 1 task assignment + next meeting | All |

---

## 1. Project One-Liner

We're building an **agentic AI system that monitors frontier AI lab publications** (Anthropic, OpenAI, DeepMind, Google Research, arXiv) and produces personalized synthesis — weekly digests, cross-lab concept trackers, and reading plans tailored to user interests.

**Positioning for the assignment brief:** "scientific research literature" = grey literature + technical research blogs from frontier AI labs + linked arXiv papers. Defensible because these are what practitioners actually read to stay current.

**Why this direction:**
- Useful to us personally — we'll use it ourselves
- Strong resume line for AI-field roles
- Novel: few tools do cross-lab synthesis well
- All sources have public APIs / RSS — no scraping risk, no account ban risk
- Fits the 4-person multi-agent architecture from Appendix C

---

## 2. Architecture Overview

```
                    ┌─────────────────────┐
                    │   User + Profile    │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │    Orchestrator     │  ← Member 1 (Hao)
                    │ (intent + routing)  │
                    └──────────┬──────────┘
                               │
         ┌─────────────────────┼─────────────────────┐
         │                     │                     │
    ┌────▼────┐          ┌─────▼─────┐         ┌────▼────┐
    │  Scout  │          │  Analyst  │         │  Critic │
    │ (fetch) │ ───────> │ +Synth    │ ──────> │ +Guards │
    └────┬────┘          └─────┬─────┘         └────┬────┘
         │                     │                     │
    Member 2               Member 3              Member 4
    (APIs, MCP)          (RAG, prompts)         (eval, HITL)
```

**The four stages of the agentic cycle map onto this as:**
- **Perceive** — Scout retrieves posts; Orchestrator parses user intent
- **Reason** — Analyst extracts structure; Synthesizer produces output with Chain-of-Thought
- **Action** — Tool calls (APIs, PDF parsing, MCP server); writing to tracker/output
- **Learn** — In-context few-shot from past good outputs; user feedback signal

---

## 3. Role Claims

Read each role. Propose a swap if you want one. Silence = agreed.

### Member 1 — Orchestrator / Team Lead
**Owner:** Hao
**Owns:**
- Overall architecture, integration, repo setup
- Orchestrator agent (intent classification, routing)
- System prompts registry (shared prompt style)
- In-context learning infrastructure (few-shot store)
- Observability (Langfuse or Phoenix)
- Token budget tracker
**Video segment:** Overview + Perceive stage + orchestration demo (~2.5 min)

### Member 2 — Scout / Source Layer
**Owner:** _____Huajie Mao________
**Owns:**
- Scout agent — multi-source retrieval (arXiv, Semantic Scholar, OpenAlex, lab RSS)
- Planning step: agent decides which sources + queries based on user goal
- PDF fetching + parsing
- Raw content storage / deduplication
- **MCP server** (bonus feature — expose sources as MCP tools)
**Video segment:** Action stage + MCP demo (~2 min)

### Member 3 — Analyst / Synthesizer
**Owner:** ______Sayang Mu_______
**Owns:**
- Analyst agent — structured extraction (category, key claim, practitioner takeaway, concepts, relation to prior work)
- Synthesizer agent — produces digests / concept trackers / comparisons / reading plans
- **Agentic RAG** over accumulated corpus (bonus feature)
- Prompt engineering + few-shot curation
**Video segment:** Reason stage + RAG demo (~2 min)

### Member 4 — Critic / Guardrails / Evaluation
**Owner:** __Jinkai_Mao__________
**Owns:**
- Critic agent — claim-level verification against sources, hallucination flagging, revision trigger
- **Advanced guardrails** (bonus feature): prompt-injection filtering, PII redaction
- Evaluation harness — test set of ~20 posts with answer keys, Analyst accuracy, Critic catch rate
- HITL checkpoints design
**Video segment:** Learn stage + Responsible AI section (~3 min — this is 25% of the grade, don't skip)

> **Note:** Member 4 presents the highest-weighted segment. It is not the leftover role.

---

## 4. Three Technical Decisions

### Decision A: Framework
- [ ] **Google ADK + Gemini** (proposed default — aligns with assignment's token budget, clean MCP/A2A support)
- [ ] LangGraph (only if someone has strong experience)
- [ ] Other: _____________

**Decided:** _____________

### Decision B: Tooling and Cadence
- **Code repo:** _____________ (GitHub recommended)
- **Docs / shared notes:** _____________ (this doc + a folder)
- **Comms channel:** _____________ (WhatsApp / Telegram / Slack)
- **Sync cadence:** _____________ (recommend 2×/week, e.g. Tue + Fri 30 min)

### Decision C: MVP Definition

**By end of Week 1 (Friday May 1), MVP = end-to-end pipeline running on 3 Anthropic blog posts, producing one rough digest with the Critic catching at least 1 issue.**

Ugly code is fine. Complete pipeline is mandatory. **Everything else is Week 2+.**

- [ ] Team agrees on this MVP definition

> Why this matters: most student multi-agent projects fail because each person builds their piece to 80% in isolation, then discovers in Week 3 that the pieces don't integrate. Integration-first beats polish-first.

---

## 5. Week 1 Task Assignment (due Friday May 1)

### Hao (Orchestrator)
- [ ] Set up shared GitHub repo with basic structure
- [ ] Set up observability (Langfuse free tier or Phoenix) — dummy trace working
- [ ] Write **interface contracts** doc (data shape passed between agents) — share by Day 2
- [ ] Build Orchestrator skeleton — takes user input, routes, assembles output; mock specialists with hardcoded returns
- [ ] User profile schema (interests, reading history placeholder)

### Member 2 (Scout)
- [ ] Scout v0 — hardcode 3 Anthropic blog URLs, fetch, return raw text + metadata (no agentic planning yet, just working retrieval)
- [ ] Research APIs (arXiv, Semantic Scholar, OpenAlex, lab RSS feeds) — auth, rate limits, doc in shared folder
- [ ] PoC PDF parsing on one arXiv paper

### Member 3 (Analyst/Synth)
- [ ] Analyst v0 — given raw post text, extract structured schema (category / key claim / takeaway / concepts); iterate prompt on 3 real posts
- [ ] Synthesizer v0 — given 3 AnalyzedPost objects, produce simple digest format
- [ ] Start collecting "good digest" examples (personal notes or existing newsletters) for later few-shot use

### Member 4 (Critic/Guard/Eval)
- [ ] Critic v0 — given Synthesizer output + originals, check factual claims for source support; output pass/fail + list of unsupported claims
- [ ] Build eval test set — 10 hand-curated posts with known correct extractions (answer key)
- [ ] Research prompt-injection patterns in academic / blog content; draft guardrail design

**End-of-week integration milestone:** Friday May 1, we run Scout → Analyst → Synthesizer → Critic on 3 real posts. Book 90 min at end of Week 1 for this.

---

## 6. Open Questions + Next Steps

**Open questions to resolve by next meeting:**
- _____________
- _____________

**Next meeting:** _____________
**Integration checkpoint session:** _____________ (end of Week 1)

---

## Appendix — Grading Rubric (for reference)

| Criterion | Weight | Where we win it |
|-----------|--------|------------------|
| Technical Competency | 25% | Multi-agent architecture, critic loop, planning visible |
| Correctness & Clarity | 25% | Clean video, every presenter understands their part |
| Responsible Agentic AI | 25% | Member 4's work — guardrails, HITL, eval, observability |
| Novelty & Originality | 10% | Cross-lab synthesis angle, personalization, citation checks |
| Bonus Features | 15% | MCP + agentic RAG + advanced guardrails (target 3) |

**Deadlines:**
- Monday May 11, 12:00 noon — video + code submission
- Friday May 15, 12:00 noon — peer evaluations

---

*Last updated: _______ by _______*
