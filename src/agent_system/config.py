"""Runtime configuration for the agent system.

Loads environment variables from ``.env`` and exposes a ``Settings`` dataclass
containing API keys, model names, data paths, and behavioural thresholds.
Agents import ``Settings`` rather than reading env vars directly so that tests
can inject alternative configurations.

STEP 1 scaffold: no logic here yet. Populated in STEP 3.
"""

# TODO (STEP 3): implement Settings dataclass, .env loading via python-dotenv,
# and loud failure at import time when required keys (e.g. GOOGLE_API_KEY)
# are missing.
