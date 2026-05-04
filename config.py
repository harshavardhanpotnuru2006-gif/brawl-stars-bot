"""
config.py — Centralised configuration loader.
All secrets are read from environment variables (or a .env file locally).
"""

import os
from dotenv import load_dotenv

# Load .env file when running locally; no-op in production
load_dotenv()


def _require(name: str) -> str:
    """Return the env-var value or raise a clear error."""
    value = os.getenv(name)
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{name}' is not set. "
            "Copy .env.example → .env and fill in the values."
        )
    return value


# ── Telegram ──────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN: str = _require("TELEGRAM_BOT_TOKEN")

# ── Brawl Stars ───────────────────────────────────────────────────────────────
BS_API_TOKEN: str = _require("BS_API_TOKEN")
BS_API_BASE_URL: str = os.getenv("BS_API_BASE_URL", "https://api.brawlstars.com/v1")

# ── Cache ─────────────────────────────────────────────────────────────────────
# How many seconds to keep the brawler list cached (default 5 min)
CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "300"))

# ── Misc ──────────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
