"""Colab bootstrap helper.

Called by the first cell of every notebook in ``notebooks/``. Ensures the
package is importable whether we are running in a fresh Colab VM or on a
teammate's laptop, without requiring the user to run shell commands by hand.

Usage (from a notebook's first cell):

    from scripts.setup_colab import ensure_environment
    ensure_environment()

STEP 1 scaffold: minimal, idempotent bootstrap. Enriched in later steps.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _in_colab() -> bool:
    try:
        import google.colab  # noqa: F401

        return True
    except ImportError:
        return False


def ensure_environment(repo_url: str | None = None) -> Path:
    """Make sure the agent_system package is importable.

    - In Colab: clones the repo (if needed) and ``pip install -e .``.
    - Locally: no-op beyond printing where the package lives.

    Returns the absolute path to the repo root.
    """

    if _in_colab():
        repo_dir = Path("/content/ca6123-frontier-lit-agent")
        if not repo_dir.exists():
            if not repo_url:
                raise RuntimeError(
                    "repo_url is required on first Colab run. Pass the HTTPS "
                    "git URL of this project."
                )
            subprocess.check_call(["git", "clone", repo_url, str(repo_dir)])
        os.chdir(repo_dir)
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", "-e", "."]
        )
        return repo_dir

    # Local path: assume we are already inside the repo.
    here = Path(__file__).resolve().parent.parent
    return here


if __name__ == "__main__":
    print(f"agent_system scaffold located at: {ensure_environment()}")
