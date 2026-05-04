"""Entry point for the frontier literature agent pipeline.

Usage:
    python main.py                          # default goal
    python main.py "summarize latest RLHF"  # custom goal
"""

import json
import sys

from agent_system.config import get_settings
from agent_system.orchestrator.agent import Orchestrator
from agent_system.schemas import UserProfile


def build_default_profile() -> UserProfile:
    return UserProfile(
        user_id="demo_user",
        interests=["large language models", "RLHF", "AI safety"],
        role_target="researcher",
        seniority="PhD student",
        reading_history=[],
    )


def main() -> None:
    goal = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "What are the latest developments in AI agent systems from major labs?"
    )

    print(f"Goal: {goal}")
    print("=" * 60)

    settings = get_settings()
    print(f"Model: {settings.model_flash} / {settings.model_pro}")
    print(f"API key: ...{settings.google_api_key[-4:]}")
    print()

    profile = build_default_profile()
    orchestrator = Orchestrator(settings)

    print("Running pipeline...")
    print()

    try:
        result = orchestrator.run(goal, profile)
    except Exception as exc:
        print(f"Pipeline failed: {exc}")
        sys.exit(1)

    # --- output ---
    draft = result.draft
    print(f"[{draft.synthesis_type.upper()}] {draft.title}")
    print(f"Revision count: {result.revision_count}  |  Final: {result.final}")
    print("-" * 60)

    for sec in draft.sections:
        if not isinstance(sec, dict):
            continue
        heading = sec.get("heading", "")
        prose = sec.get("prose", "")
        claims = sec.get("claims", [])
        if heading:
            print(f"\n## {heading}")
        if prose:
            print(prose)
        for c in claims:
            text = c.text if hasattr(c, "text") else c.get("text", "")
            quotes = (
                c.supporting_quotes
                if hasattr(c, "supporting_quotes")
                else c.get("supporting_quotes", [])
            )
            if text:
                print(f"\n  Claim: {text}")
            if quotes:
                print(f"  Evidence: {quotes[0][:120]}...")

    print("\n" + "-" * 60)
    report = result.critic_report
    print(f"Critic: {report.num_unsupported} unsupported claim(s)")
    print(f"Persisted to SQLite: {settings.sqlite_path}")

    # dump full JSON
    out_path = settings.data_dir / "last_run.json"
    settings.ensure_dirs()
    out_path.write_text(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    print(f"Full output: {out_path}")


if __name__ == "__main__":
    main()