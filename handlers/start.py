"""
handlers/start.py — /start command handler.
"""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import CommandHandler, ContextTypes

from utils.keyboards import main_menu_keyboard

logger = logging.getLogger(__name__)

WELCOME_TEXT = (
    "🌟 *Welcome to the Brawl Stars Smart Assistant!* 🌟\n\n"
    "I'll help you:\n"
    "• ⚔️ Find the *best builds* for any brawler\n"
    "• 🗺️ Discover the *best maps* for your playstyle\n"
    "• 💰 Plan smart *upgrade strategies* based on your coins\n"
    "• 🏆 Check the *top meta picks* right now\n\n"
    "Tap a button below to get started! 👇"
)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /start command."""
    logger.info("User %s triggered /start", update.effective_user.id)
    await update.message.reply_text(
        WELCOME_TEXT,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /help command."""
    help_text = (
        "📖 *Brawl Stars Smart Assistant — Help*\n\n"
        "*/start* — Show the main menu\n"
        "*/help* — Show this message\n"
        "*/meta* — Show current top meta brawlers\n"
        "*/random* — Get a random brawler suggestion\n\n"
        "Use the inline buttons to navigate — no typing needed! 🎮"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


def register(application) -> None:
    """Register all handlers in this module."""
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
