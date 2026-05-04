"""
bot.py — Main entry point for the Brawl Stars Smart Assistant Bot.

Run:
    python bot.py
"""

from __future__ import annotations

import logging
import sys

from telegram.ext import Application

import config  # noqa: F401 — validates env vars on import
from config import LOG_LEVEL, TELEGRAM_BOT_TOKEN
from handlers import brawler, start, strategy

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
def create_application() -> Application:
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # ── Handler registration order matters!
    # Strategy ConversationHandler must come before generic brawler callbacks
    # so that "strategy:<id>" callbacks are intercepted correctly.
    strategy.register(app)   # ConversationHandler (entry: strategy:<id>)
    brawler.register(app)    # All other brawler/menu callbacks
    start.register(app)      # /start, /help commands

    logger.info("All handlers registered.")
    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    logger.info("Starting Brawl Stars Smart Assistant Bot…")
    app = create_application()
    logger.info("Bot is running. Press Ctrl+C to stop.")
    app.run_polling(
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
