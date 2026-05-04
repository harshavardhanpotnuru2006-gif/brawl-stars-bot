"""
handlers/strategy.py — Upgrade strategy flow with coin input.

Conversation states:
    WAITING_FOR_COINS  — bot asked user to enter their coin count
"""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from services import api_service
from services import recommendation_engine as engine
from utils.keyboards import cancel_keyboard, post_strategy_keyboard

logger = logging.getLogger(__name__)

# ConversationHandler state
WAITING_FOR_COINS = 1


# ---------------------------------------------------------------------------
# Entry point — triggered by callback "strategy:<brawler_id>"
# ---------------------------------------------------------------------------
async def strategy_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    brawler_id = int(query.data.split(":")[1])
    context.user_data["strategy_brawler_id"] = brawler_id

    # Fetch name for display
    try:
        brawler = await api_service.get_brawler_by_id(brawler_id)
        name = brawler.get("name", "your brawler") if brawler else "your brawler"
    except Exception:
        name = "your brawler"

    context.user_data["strategy_brawler_name"] = name

    text = (
        f"💰 *Upgrade Strategy — {name}*\n\n"
        "How many coins do you currently have?\n"
        "_(Enter a number, e.g. `2500`)_"
    )
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=cancel_keyboard(brawler_id),
    )
    return WAITING_FOR_COINS


# ---------------------------------------------------------------------------
# Receive coin input
# ---------------------------------------------------------------------------
async def receive_coins(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = (update.message.text or "").strip()

    # Validate input
    if not raw.isdigit():
        await update.message.reply_text(
            "⚠️ Please enter a *valid number* (digits only), e.g. `1500`.",
            parse_mode="Markdown",
        )
        return WAITING_FOR_COINS

    coins = int(raw)

    if coins < 0 or coins > 10_000_000:
        await update.message.reply_text(
            "⚠️ That doesn't look right. Please enter a coin count between 0 and 10,000,000."
        )
        return WAITING_FOR_COINS

    brawler_id: int = context.user_data.get("strategy_brawler_id", 0)

    try:
        brawler = await api_service.get_brawler_by_id(brawler_id)
    except Exception as exc:
        await update.message.reply_text(f"⚠️ Error fetching brawler data: {exc}")
        return ConversationHandler.END

    if not brawler:
        await update.message.reply_text("❌ Brawler not found. Please start over.")
        return ConversationHandler.END

    strategy = engine.build_upgrade_strategy(brawler, coins)
    name = brawler.get("name", "Unknown")

    priority_text = "\n".join(strategy.priority_order)

    text = (
        f"📊 *Upgrade Strategy — {name}*\n"
        f"💰 Your Coins: *{coins:,}*\n"
        f"📈 Tier: {strategy.tier_label}\n"
        f"🎭 Role: *{strategy.role}*\n\n"
        f"*Recommended Power Level:* ⚡ {strategy.recommended_level}\n\n"
        f"*Priority Order:*\n{priority_text}\n\n"
        f"💡 *Strategy Notes:*\n{strategy.budget_notes}\n\n"
        f"─────────────────\n"
        f"*Best Build for {name}:*\n"
        f"⭐ Star Power: {strategy.build.star_power}\n"
        f"🔧 Gadget: {strategy.build.gadget}\n"
        f"⚙️ Gears: {' + '.join(strategy.build.gears)}\n\n"
        f"🎯 *Role Tip:*\n{strategy.role_tip}"
    )

    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=post_strategy_keyboard(brawler_id),
    )
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# Cancel
# ---------------------------------------------------------------------------
async def cancel_strategy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle ❌ Cancel button during coin input."""
    query = update.callback_query
    await query.answer()

    brawler_id: int = context.user_data.get("strategy_brawler_id", 0)
    name: str = context.user_data.get("strategy_brawler_name", "brawler")

    from utils.keyboards import brawler_options_keyboard

    await query.edit_message_text(
        f"❌ Strategy cancelled.\n\n🦸 *{name}* — choose another option:",
        parse_mode="Markdown",
        reply_markup=brawler_options_keyboard(brawler_id),
    )
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
def build_conversation_handler() -> ConversationHandler:
    """
    Return a ConversationHandler for the upgrade strategy flow.
    This must be registered BEFORE the generic brawler CallbackQueryHandlers.
    """
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(strategy_entry, pattern=r"^strategy:\d+$"),
        ],
        states={
            WAITING_FOR_COINS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_coins),
                # Allow cancellation mid-flow
                CallbackQueryHandler(cancel_strategy, pattern=r"^brawler:\d+$"),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_strategy, pattern=r"^brawler:\d+$"),
        ],
        # Allow the conversation to run per-user across all chats
        per_message=False,
    )


def register(application) -> None:
    """Register the strategy ConversationHandler."""
    application.add_handler(build_conversation_handler())
