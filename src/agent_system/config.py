"""Runtime configuration for the agent system.

Loads environment variables from ``.env`` (via ``python-dotenv``) and
exposes a frozen-ish ``Settings`` dataclass containing API keys, model
names, data paths, and behavioural thresholds. Agents import
``Settings`` rather than reading env vars directly so tests can inject
alternative configurations.

Loud-failure contract: if ``GOOGLE_API_KEY`` is missing the very first
``get_settings()`` call raises ``RuntimeError`` with a message pointing
the user at ``.env.example``. Other keys (Langfuse) are optional — the
observability layer falls back to local-only token logging when they
are absent.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:  # python-dotenv not installed yet — env vars only
    def load_dotenv(*_args, **_kwargs):  # type: ignore
        return False

# repo root: src/agent_system/config.py -> parents[2]
REPO_ROOT: Path = Path(__file__).resolve().parents[2]


def _truthy(value: Optional[str]) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _resolve(p: Path | str) -> Path:
    """Resolve a path, treating relative paths as relative to REPO_ROOT."""

    pp = Path(p)
    return pp if pp.is_absolute() else (REPO_ROOT / pp)


def _parse_int(value: Optional[str], default: int) -> int:
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default


@dataclass
class Settings:
    """Runtime configuration. Construct via :meth:`from_env`."""

    google_api_key: str

    model_flash: str = "gemini-2.0-flash"
    model_pro: str = "gemini-2.5-pro"
    embedding_model: str = "text-embedding-004"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    data_dir: Path = field(default_factory=lambda: REPO_ROOT / "data")
    sqlite_path: Path = field(
        default_factory=lambda: REPO_ROOT / "data" / "agent_system.sqlite"
    )
    chroma_dir: Path = field(default_factory=lambda: REPO_ROOT / "data" / "chroma")
    token_log_path: Path = field(
        default_factory=lambda: REPO_ROOT / "data" / "token_log.jsonl"
    )

    max_revisions: int = 2
    critic_unsupported_threshold: int = 1
    dev_mode: bool = False

    # ------------------------------------------------------------------

    @classmethod
    def from_env(cls, env_file: Optional[Path | str] = None) -> "Settings":
        """Build a Settings from environment variables.

        Priority: explicit ``env_file`` > project ``.env`` > current
        process environment. Missing ``GOOGLE_API_KEY`` raises.
        """

        if env_file is not None:
            load_dotenv(Path(env_file), override=False)
        else:
            default_env = REPO_ROOT / ".env"
            if default_env.exists():
                load_dotenv(default_env, override=False)

        google_api_key = os.environ.get("GOOGLE_API_KEY", "").strip()
        if not google_api_key:
            raise RuntimeError(
                "GOOGLE_API_KEY is required but missing. "
                "Copy .env.example to .env and fill in your Gemini API key."
            )

        data_dir = _resolve(os.environ.get("DATA_DIR", "data"))
        sqlite_path = _resolve(
            os.environ.get("SQLITE_PATH", str(data_dir / "agent_system.sqlite"))
        )
        chroma_dir = _resolve(
            os.environ.get("CHROMA_DIR", str(data_dir / "chroma"))
        )
        token_log_path = _resolve(
            os.environ.get("TOKEN_LOG_PATH", str(data_dir / "token_log.jsonl"))
        )

        return cls(
            google_api_key=google_api_key,
            model_flash=os.environ.get("GEMINI_MODEL_FLASH", "gemini-2.0-flash"),
            model_pro=os.environ.get("GEMINI_MODEL_PRO", "gemini-2.5-pro"),
            embedding_model=os.environ.get(
                "GEMINI_EMBEDDING_MODEL", "text-embedding-004"
            ),
            langfuse_public_key=os.environ.get("LANGFUSE_PUBLIC_KEY", "").strip(),
            langfuse_secret_key=os.environ.get("LANGFUSE_SECRET_KEY", "").strip(),
            langfuse_host=os.environ.get(
                "LANGFUSE_HOST", "https://cloud.langfuse.com"
            ).strip(),
            data_dir=data_dir,
            sqlite_path=sqlite_path,
            chroma_dir=chroma_dir,
            token_log_path=token_log_path,
            max_revisions=_parse_int(os.environ.get("MAX_REVISIONS"), 2),
            critic_unsupported_threshold=_parse_int(
                os.environ.get("CRITIC_UNSUPPORTED_THRESHOLD"), 1
            ),
            dev_mode=_truthy(os.environ.get("DEV_MODE")),
        )

    @property
    def has_langfuse(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    def ensure_dirs(self) -> None:
        """Create on-disk dirs lazily (``data/`` is gitignored)."""

        for p in (self.data_dir, self.chroma_dir, self.sqlite_path.parent):
            p.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide singleton. Loaded on first access; raises if invalid."""

    return Settings.from_env()


def reset_settings_cache() -> None:
    """Drop the cached Settings — used by tests that mutate env vars."""

    get_settings.cache_clear()
