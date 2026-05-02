"""Orchestrator agent built on Google ADK.

The Orchestrator owns intent classification, planning, sub-agent
routing, the Critic revision loop, and final assembly of the
:class:`VerifiedSynthesis`. Two HITL checkpoints (plan approval and
synthesis review) keep a human in the loop.

Composition with ADK primitives::

    SequentialAgent("orchestrator_pipeline")
      ├── Agent("intent_classifier")          # Gemini Flash, JSON output
      ├── Agent("planner")                    # Gemini Flash, JSON output
      ├── (Scout / Analyst — appended once teammates expose ADK Agents)
      └── LoopAgent("critic_revision_loop")
            ├── Agent("synthesizer")
            └── Agent("critic")               # escalates when accepted
            max_iterations = settings.max_revisions + 1

The two LLM-driven steps that *belong* to the Orchestrator
(intent classification + planning) are full ADK Agents. The four
downstream agents (Scout, Analyst, Synthesizer, Critic) are owned by
other team members; while their classes are still plain-Python stubs
(STEP 6) the Orchestrator drives them in Python because the data
flowing between them is strongly typed (``RawPost`` → ``AnalyzedPost`` →
``DraftSynthesis`` → ``CriticReport`` → ``VerifiedSynthesis``) and
ADK's session-state dict layer would only obscure that. As soon as
those teammates wrap their work as ADK ``Agent``s, ``build_pipeline``
composes them into the same ``SequentialAgent`` end-to-end.

Pipeline (each step wrapped in an observability span)::

     1. Input guardrail
     2. ADK ``intent_classifier`` (Gemini Flash, strict JSON)
     3. ADK ``planner``           (Gemini Flash, strict JSON)
     4. HITL #1 — plan approval (callback)
     5. Scout: plan_sources + fetch
     6. Analyst: analyze_batch
     7. Synthesizer: synthesize
     8. Critic loop, capped at ``settings.max_revisions``
     9. HITL #2 — synthesis review (callback may edit)
    10. Output guardrail
    11. Persist VerifiedSynthesis + feedback row
    12. Return VerifiedSynthesis
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from google.adk.agents import Agent, LoopAgent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from agent_system.analyst.agent import Analyst
from agent_system.config import Settings, get_settings
from agent_system.critic.agent import Critic
from agent_system.guardrails import run_guardrails
from agent_system.observability.tracing import trace_span
from agent_system.prompts import load_prompt
from agent_system.schemas import (
    AnalyzedPost,
    DraftSynthesis,
    ExecutionPlan,
    RawPost,
    SourcePlan,
    UserProfile,
    VerifiedSynthesis,
)
from agent_system.scout.agent import Scout
from agent_system.storage import db as storage_db
from agent_system.synthesizer.agent import Synthesizer

logger = logging.getLogger(__name__)

APP_NAME = "frontier_lit_agent"

VALID_INTENTS: tuple[str, ...] = (
    "digest",
    "tracker",
    "comparison",
    "reading_plan",
)

AVAILABLE_SOURCES: tuple[str, ...] = (
    "anthropic",
    "openai",
    "deepmind",
    "google_research",
    "meta_ai",
    "hugging_face",
    "arxiv_cs_ai",
    "semantic_scholar",
    "openalex",
)

INTENT_OUTPUT_KEY = "intent_payload"
PLAN_OUTPUT_KEY = "execution_plan"

PlanCallback = Callable[[ExecutionPlan], bool]
SynthesisCallback = Callable[[VerifiedSynthesis], VerifiedSynthesis]


def _auto_approve_plan(_: ExecutionPlan) -> bool:
    return True


def _auto_accept_synthesis(verified: VerifiedSynthesis) -> VerifiedSynthesis:
    return verified


# ---------------------------------------------------------------------------
# ADK agent factories
# ---------------------------------------------------------------------------


def build_intent_agent(settings: Settings) -> Agent:
    """ADK ``Agent`` (LlmAgent) that classifies user intent.

    Uses Gemini Flash with ``response_mime_type='application/json'`` so the
    raw response stored in ``state[INTENT_OUTPUT_KEY]`` is already parseable
    JSON of the form ``{"intent", "confidence", "reasoning"}``.
    """

    return Agent(
        name="intent_classifier",
        model=settings.model_flash,
        description=(
            "Classify a user goal into exactly one of: digest, tracker, "
            "comparison, reading_plan. Output strict JSON."
        ),
        instruction=load_prompt("orchestrator_intent"),
        output_key=INTENT_OUTPUT_KEY,
        generate_content_config=genai_types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )


def build_planner_agent(settings: Settings) -> Agent:
    """ADK ``Agent`` that produces a concrete ExecutionPlan JSON.

    The list of allowed sources is baked into the system prompt at
    construction time (``load_prompt(... available_sources=...)``); only
    the user goal / intent / profile flow through the user message at
    runtime.
    """

    instruction = load_prompt(
        "orchestrator_planner",
        available_sources=", ".join(AVAILABLE_SOURCES),
    )
    return Agent(
        name="planner",
        model=settings.model_flash,
        description=(
            "Given a classified intent + user goal + profile, produce an "
            "ExecutionPlan: sources to query, time window, filter keywords, "
            "max_posts, synthesis_type. Output strict JSON."
        ),
        instruction=instruction,
        output_key=PLAN_OUTPUT_KEY,
        generate_content_config=genai_types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )


def build_pipeline(
    settings: Settings,
    *,
    intent_agent: Agent,
    planner_agent: Agent,
    scout_agent: Agent | None = None,
    analyst_agent: Agent | None = None,
    synthesizer_agent: Agent | None = None,
    critic_agent: Agent | None = None,
) -> SequentialAgent:
    """Compose the full ADK pipeline.

    Always includes the two orchestrator-owned agents. The four
    downstream slots are appended only when the corresponding teammate
    has wrapped their work as an ADK ``Agent``; otherwise the
    Orchestrator drives them via plain Python over typed dataclasses.
    """

    sub_agents: list[Any] = [intent_agent, planner_agent]
    if scout_agent is not None:
        sub_agents.append(scout_agent)
    if analyst_agent is not None:
        sub_agents.append(analyst_agent)
    if synthesizer_agent is not None and critic_agent is not None:
        critic_loop = LoopAgent(
            name="critic_revision_loop",
            description=(
                "Synthesize, then critique. Loop until the Critic accepts "
                "(escalates) or max_iterations is reached."
            ),
            sub_agents=[synthesizer_agent, critic_agent],
            max_iterations=int(settings.max_revisions) + 1,
        )
        sub_agents.append(critic_loop)
    return SequentialAgent(
        name="orchestrator_pipeline",
        description="End-to-end frontier literature synthesis pipeline.",
        sub_agents=sub_agents,
    )


# ---------------------------------------------------------------------------
# Orchestrator class
# ---------------------------------------------------------------------------


class Orchestrator:
    """Coordinates the multi-agent pipeline.

    Sub-agents are injected via the constructor so unit tests can hand
    in mocks; in production each defaults to the real implementation
    built by the corresponding teammate.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        scout: Scout | None = None,
        analyst: Analyst | None = None,
        synthesizer: Synthesizer | None = None,
        critic: Critic | None = None,
        on_plan_ready: PlanCallback | None = None,
        on_synthesis_ready: SynthesisCallback | None = None,
        intent_agent: Agent | None = None,
        planner_agent: Agent | None = None,
        session_service: Any | None = None,
    ) -> None:
        self.settings = settings if settings is not None else get_settings()
        self.scout = scout if scout is not None else Scout(self.settings)
        self.analyst = analyst if analyst is not None else Analyst(self.settings)
        self.synthesizer = (
            synthesizer if synthesizer is not None else Synthesizer(self.settings)
        )
        self.critic = critic if critic is not None else Critic(self.settings)
        self.on_plan_ready = on_plan_ready or _auto_approve_plan
        self.on_synthesis_ready = on_synthesis_ready or _auto_accept_synthesis

        self.intent_agent = intent_agent or build_intent_agent(self.settings)
        self.planner_agent = planner_agent or build_planner_agent(self.settings)
        self.pipeline = build_pipeline(
            self.settings,
            intent_agent=self.intent_agent,
            planner_agent=self.planner_agent,
        )
        self._session_service = session_service or InMemorySessionService()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, user_goal: str, profile: UserProfile) -> VerifiedSynthesis:
        """Synchronous facade — internally drives the async ADK runner."""

        return asyncio.run(self.run_async(user_goal, profile))

    async def run_async(
        self, user_goal: str, profile: UserProfile
    ) -> VerifiedSynthesis:
        """Execute the full pipeline and return a :class:`VerifiedSynthesis`."""

        with trace_span("orchestrator.run"):
            sanitized = self._guard_input(user_goal)
            session_id = await self._create_session(profile, sanitized)

            intent, intent_reason = await self._classify_intent(
                sanitized, profile, session_id
            )
            plan = await self._generate_plan(
                sanitized, intent, profile, intent_reason, session_id
            )

            if not self._approve_plan(plan):
                raise RuntimeError("User rejected the execution plan; aborting run.")

            raw_posts = self._run_scout(sanitized, profile, plan)
            analyzed = self._run_analyst(raw_posts)
            draft = self._run_synthesizer(analyzed, profile, plan.synthesis_type)
            verified = self._critic_loop(draft, analyzed)
            verified = self._approve_synthesis(verified)
            self._guard_output(verified)
            self._persist(verified, profile, plan, sanitized)
            return verified

    # ------------------------------------------------------------------
    # ADK invocation
    # ------------------------------------------------------------------

    async def _create_session(self, profile: UserProfile, user_goal: str) -> str:
        session_id = f"sess-{uuid.uuid4().hex[:10]}"
        await self._session_service.create_session(
            app_name=APP_NAME,
            user_id=profile.user_id,
            session_id=session_id,
            state={
                "user_goal": user_goal,
                "user_profile_summary": self._summarise_profile(profile),
            },
        )
        return session_id

    async def _invoke_agent(
        self,
        agent: Agent,
        user_text: str,
        profile: UserProfile,
        session_id: str,
        output_key: str,
    ) -> dict[str, Any]:
        """Drive one ADK Agent end-to-end and return its parsed JSON output."""

        runner = Runner(
            app_name=APP_NAME,
            agent=agent,
            session_service=self._session_service,
        )
        message = genai_types.Content(
            role="user", parts=[genai_types.Part(text=user_text)]
        )
        async for _event in runner.run_async(
            user_id=profile.user_id,
            session_id=session_id,
            new_message=message,
        ):
            # Drain all events; the agent's final response is captured by ADK
            # into session.state[output_key] thanks to ``output_key=`` on the
            # Agent. We don't need to inspect the events here.
            pass

        session = await self._session_service.get_session(
            app_name=APP_NAME, user_id=profile.user_id, session_id=session_id
        )
        raw = session.state.get(output_key, "")
        if isinstance(raw, dict):
            return raw
        return _parse_json_or_raise(str(raw))

    async def _classify_intent(
        self, user_goal: str, profile: UserProfile, session_id: str
    ) -> tuple[str, str]:
        with trace_span("orchestrator.intent"):
            user_text = (
                f"User goal: {user_goal}\n"
                f"User profile: {self._summarise_profile(profile)}"
            )
            payload = await self._invoke_agent(
                self.intent_agent,
                user_text,
                profile,
                session_id,
                INTENT_OUTPUT_KEY,
            )
            intent = str(payload.get("intent", "digest")).strip().lower()
            if intent not in VALID_INTENTS:
                logger.warning(
                    "Unknown intent %r — falling back to 'digest'.", intent
                )
                intent = "digest"
            return intent, str(payload.get("reasoning", "")).strip()

    async def _generate_plan(
        self,
        user_goal: str,
        intent: str,
        profile: UserProfile,
        intent_reasoning: str,
        session_id: str,
    ) -> ExecutionPlan:
        with trace_span("orchestrator.plan"):
            user_text = (
                f"User goal: {user_goal}\n"
                f"Classified intent: {intent}\n"
                f"Intent reasoning: {intent_reasoning}\n"
                f"User profile: {self._summarise_profile(profile)}"
            )
            payload = await self._invoke_agent(
                self.planner_agent,
                user_text,
                profile,
                session_id,
                PLAN_OUTPUT_KEY,
            )
            return self._payload_to_plan(payload, intent, profile, intent_reasoning)

    def _payload_to_plan(
        self,
        payload: dict[str, Any],
        intent: str,
        profile: UserProfile,
        intent_reasoning: str,
    ) -> ExecutionPlan:
        sp_payload = payload.get("source_plan") or {}
        sources = self._coerce_sources(sp_payload.get("sources_to_query"))
        time_window = self._coerce_int(
            sp_payload.get("time_window_days"), default=7, lo=1
        )
        keywords = [
            str(k).strip()
            for k in (sp_payload.get("filter_keywords") or [])
            if str(k).strip()
        ]
        max_posts = self._coerce_int(
            sp_payload.get("max_posts"), default=20, lo=1, hi=100
        )
        source_plan = SourcePlan(
            sources_to_query=sources,
            time_window_days=time_window,
            filter_keywords=keywords,
            max_posts=max_posts,
        )
        synthesis_type = str(payload.get("synthesis_type", intent)).strip().lower()
        if synthesis_type not in VALID_INTENTS:
            synthesis_type = intent
        plan = ExecutionPlan(
            intent=intent,
            source_plan=source_plan,
            synthesis_type=synthesis_type,
            user_profile_summary=self._summarise_profile(profile),
            reasoning=str(payload.get("reasoning", intent_reasoning)).strip(),
        )
        logger.info(
            "ExecutionPlan: intent=%s synthesis=%s sources=%s window=%dd posts<=%d",
            plan.intent,
            plan.synthesis_type,
            sources,
            time_window,
            max_posts,
        )
        return plan

    # ------------------------------------------------------------------
    # HITL + guardrails + persist
    # ------------------------------------------------------------------

    def _guard_input(self, user_goal: str) -> str:
        with trace_span("orchestrator.guardrail_input"):
            result = run_guardrails(user_goal, "input")
            if not result.safe:
                raise ValueError(f"Input rejected by guardrails: {result.reason}")
            return result.sanitized_text or user_goal

    def _approve_plan(self, plan: ExecutionPlan) -> bool:
        with trace_span("orchestrator.hitl_plan"):
            return bool(self.on_plan_ready(plan))

    def _approve_synthesis(self, verified: VerifiedSynthesis) -> VerifiedSynthesis:
        with trace_span("orchestrator.hitl_synthesis"):
            edited = self.on_synthesis_ready(verified)
            return edited if edited is not None else verified

    def _guard_output(self, verified: VerifiedSynthesis) -> None:
        with trace_span("orchestrator.guardrail_output"):
            text = self._render_for_guardrail(verified.draft)
            result = run_guardrails(text, "output")
            if not result.safe:
                raise ValueError(f"Output rejected by guardrails: {result.reason}")

    def _persist(
        self,
        verified: VerifiedSynthesis,
        profile: UserProfile,
        plan: ExecutionPlan,
        user_goal: str,
    ) -> None:
        with trace_span("orchestrator.persist"):
            try:
                storage_db.save_synthesis(verified, self.settings)
            except Exception:
                # Storage failure must not kill the run — surface via logs only.
                logger.exception("Failed to persist VerifiedSynthesis")
            feedback_record = {
                "user_id": profile.user_id,
                "user_goal": user_goal,
                "intent": plan.intent,
                "synthesis_type": plan.synthesis_type,
                "revision_count": verified.revision_count,
                "final": verified.final,
                "logged_at": datetime.now(timezone.utc).isoformat(),
            }
            try:
                storage_db.save_user_feedback(feedback_record, self.settings)
            except Exception:
                logger.exception("Failed to persist user_feedback row")

    # ------------------------------------------------------------------
    # Sub-agent calls (Python — typed schemas)
    # ------------------------------------------------------------------

    def _run_scout(
        self, user_goal: str, profile: UserProfile, plan: ExecutionPlan
    ) -> list[RawPost]:
        with trace_span("scout.plan_and_fetch"):
            scout_plan = self.scout.plan_sources(user_goal, profile)
            merged = self._merge_source_plans(plan.source_plan, scout_plan)
            return list(self.scout.fetch(merged))

    def _run_analyst(self, raw_posts: list[RawPost]) -> list[AnalyzedPost]:
        with trace_span("analyst.analyze_batch"):
            return list(self.analyst.analyze_batch(raw_posts))

    def _run_synthesizer(
        self,
        analyzed: list[AnalyzedPost],
        profile: UserProfile,
        synthesis_type: str,
    ) -> DraftSynthesis:
        with trace_span("synthesizer.synthesize"):
            return self.synthesizer.synthesize(analyzed, profile, synthesis_type)

    def _critic_loop(
        self, draft: DraftSynthesis, analyzed: list[AnalyzedPost]
    ) -> VerifiedSynthesis:
        with trace_span("critic.loop"):
            report = self.critic.review(draft, analyzed)
            revisions = 0
            cap = max(0, int(self.settings.max_revisions))
            while report.revision_needed and revisions < cap:
                with trace_span(f"synthesizer.revise.{revisions + 1}"):
                    draft = self.synthesizer.revise(draft, report.revision_notes)
                report = self.critic.review(draft, analyzed)
                revisions += 1
            final = not report.revision_needed
            if not final:
                logger.warning(
                    "Critic still flagged %d unsupported claim(s) after %d revision(s); "
                    "surfacing to user with final=False.",
                    report.num_unsupported,
                    revisions,
                )
            return VerifiedSynthesis(
                draft=draft,
                critic_report=report,
                revision_count=revisions,
                final=final,
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _summarise_profile(self, profile: UserProfile) -> str:
        parts = [
            f"role_target={profile.role_target}",
            f"seniority={profile.seniority}",
            f"interests={', '.join(profile.interests)}",
        ]
        if profile.reading_history:
            parts.append(f"posts_read={len(profile.reading_history)}")
        return "; ".join(parts)

    def _coerce_sources(self, raw: Any) -> list[str]:
        if not raw:
            return list(AVAILABLE_SOURCES[:3])
        cleaned: list[str] = []
        for item in raw:
            s = str(item).strip().lower().replace(" ", "_")
            if s and s in AVAILABLE_SOURCES and s not in cleaned:
                cleaned.append(s)
        return cleaned or list(AVAILABLE_SOURCES[:3])

    @staticmethod
    def _coerce_int(
        value: Any, *, default: int, lo: int = 0, hi: int | None = None
    ) -> int:
        try:
            n = int(value) if value is not None else default
        except (TypeError, ValueError):
            n = default
        if n < lo:
            n = lo
        if hi is not None and n > hi:
            n = hi
        return n

    def _merge_source_plans(
        self, planner_plan: SourcePlan, scout_plan: SourcePlan
    ) -> SourcePlan:
        """Trust the Orchestrator's planner for breadth, but let Scout's own
        planning step refine details (e.g. add ``semantic_scholar`` when the
        goal needs citation-graph traversal)."""

        merged_sources: list[str] = list(planner_plan.sources_to_query)
        for s in scout_plan.sources_to_query:
            if s not in merged_sources:
                merged_sources.append(s)
        merged_keywords: list[str] = list(planner_plan.filter_keywords)
        for k in scout_plan.filter_keywords:
            if k not in merged_keywords:
                merged_keywords.append(k)
        return SourcePlan(
            sources_to_query=merged_sources,
            time_window_days=max(
                planner_plan.time_window_days, scout_plan.time_window_days
            ),
            filter_keywords=merged_keywords,
            max_posts=max(planner_plan.max_posts, scout_plan.max_posts),
        )

    def _render_for_guardrail(self, draft: DraftSynthesis) -> str:
        chunks: list[str] = [draft.title or ""]
        for section in draft.sections or []:
            if not isinstance(section, dict):
                continue
            heading = section.get("heading", "")
            prose = section.get("prose", "")
            chunks.append(f"## {heading}\n{prose}")
        return "\n\n".join(chunks).strip()


def _parse_json_or_raise(text: str) -> dict[str, Any]:
    """Decode a JSON object from raw LLM text, tolerating fenced markdown."""

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned[:4].lower() == "json":
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise
