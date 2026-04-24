"""CLI entrypoint for the evaluation harness.

Runs every fixture in ``tests/eval_set/posts/`` through the full agent stack
and diffs the output against the matching answer key. Prints a scorecard and
writes a JSON summary to ``data/eval_runs/<timestamp>.json``.

STEP 1 scaffold: no-op CLI so the script exists and is importable.
Real logic lands alongside the Critic/Eval work in Week 1 Day 3+.
"""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    # TODO (Member 4): wire the eval loop in here.
    print("run_eval.py: scaffold only, no eval logic yet.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
