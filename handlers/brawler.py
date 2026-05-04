"""
handlers/brawler.py — Brawler selection, build, and map handlers.
"""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from services import api_service
from services import recommendation_engine as engine
from utils.keyboards import (
    back_to_main_keyboard,
    brawler_list_keyboard,
    brawler_options_keyboard,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Brawler list
# ---------------------------------------------------------------------------
async def show_brawler_list(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 0) -> None:
    """Display paginated brawler selection keyboard."""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        brawlers = await api_service.get_all_brawlers()
    except Exception as exc:
        logger.exception("Failed to fetch brawlers")
        text = f"⚠️ Could not load brawler list: {exc}\nPlease try again in a moment."
        if query:
            await query.edit_message_text(text)
        else:
            await update.message.reply_text(text)
        return

    total = len(brawlers)
    text = (
        f"🦸 *Choose a Brawler* ({total} available)\n"
        "Tap a brawler to see build, map, and upgrade recommendations:"
    )
    keyboard = brawler_list_keyboard(brawlers, page=page)

    if query:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def handle_brawler_page(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle brawler_page:<n> callback — navigate pages."""
    query = update.callback_query
    await query.answer()
    page = int(query.data.split(":")[1])
    await show_brawler_list(update, context, page=page)


# ---------------------------------------------------------------------------
# Brawler detail options
# ---------------------------------------------------------------------------
async def handle_brawler_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show the option menu for a selected brawler."""
    query = update.callback_query
    await query.answer()

    brawler_id = int(query.data.split(":")[1])

    try:
        brawler = await api_service.get_brawler_by_id(brawler_id)
    except Exception as exc:
        logger.exception("Failed to fetch brawler %d", brawler_id)
        await query.edit_message_text(f"⚠️ Error fetching brawler data: {exc}")
        return

    if not brawler:
        await query.edit_message_text("❌ Brawler not found. Please try again.")
        return

    name = brawler.get("name", "Unknown")
    role = engine.classify_role(name)
    star_powers = brawler.get("starPowers", [])
    gadgets = brawler.get("gadgets", [])

    sp_names = ", ".join(sp.get("name", "?") for sp in star_powers) or "None"
    g_names = ", ".join(g.get("name", "?") for g in gadgets) or "None"

    text = (
        f"🦸 *{name}*\n"
        f"🎭 Role: *{role}*\n\n"
        f"⭐ Star Powers: {sp_names}\n"
        f"🔧 Gadgets: {g_names}\n\n"
        "What would you like to know? 👇"
    )

    # Store brawler_id in user_data for strategy flow
    context.user_data["selected_brawler_id"] = brawler_id
    context.user_data["selected_brawler_name"] = name

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=brawler_options_keyboard(brawler_id),
    )


# ---------------------------------------------------------------------------
# Best Build
# ---------------------------------------------------------------------------
async def handle_build(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    brawler_id = int(query.data.split(":")[1])

    try:
        brawler = await api_service.get_brawler_by_id(brawler_id)
    except Exception as exc:
        await query.edit_message_text(f"⚠️ Error: {exc}")
        return

    if not brawler:
        await query.edit_message_text("❌ Brawler not found.")
        return

    build = engine.get_build_info(brawler)
    name = brawler.get("name", "Unknown")

    text = (
        f"⚔️ *Best Build — {name}*\n\n"
        f"🎭 Role: *{build['role']}*\n\n"
        f"⭐ *Star Power:* {build['star_power']}\n"
        f"🔧 *Gadget:* {build['gadget']}\n"
        f"⚙️ *Gears:* {' + '.join(build['gears'])}\n\n"
        f"💡 *Role Tip:*\n{build['role_tip']}"
    )

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=brawler_options_keyboard(brawler_id),
    )


# ---------------------------------------------------------------------------
# Best Maps
# ---------------------------------------------------------------------------
async def handle_maps(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    brawler_id = int(query.data.split(":")[1])

    try:
        brawler = await api_service.get_brawler_by_id(brawler_id)
    except Exception as exc:
        await query.edit_message_text(f"⚠️ Error: {exc}")
        return

    if not brawler:
        await query.edit_message_text("❌ Brawler not found.")
        return

    maps = engine.get_best_maps(brawler)
    name = brawler.get("name", "Unknown")
    role = engine.classify_role(name)

    maps_text = "\n".join(maps)
    text = (
        f"🗺️ *Best Maps — {name}* ({role})\n\n"
        f"{maps_text}\n\n"
        "💡 _Maps listed are *mode types* — specific map names change with each season._"
    )

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=brawler_options_keyboard(brawler_id),
    )


# ---------------------------------------------------------------------------
# Main menu & top meta / random handlers
# ---------------------------------------------------------------------------
async def handle_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from utils.keyboards import main_menu_keyboard
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🌟 *Brawl Stars Smart Assistant*\n\nChoose an option below:",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def handle_top_meta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    try:
        brawlers = await api_service.get_all_brawlers()
    except Exception as exc:
        await query.edit_message_text(f"⚠️ Error: {exc}")
        return

    top = engine.get_top_meta_brawlers(brawlers, count=5)
    lines = []
    for i, b in enumerate(top, 1):
        role = engine.classify_role(b.get("name", ""))
        lines.append(f"{i}. 🦸 *{b['name']}* — {role}")

    text = (
        "🏆 *Current Top Meta Brawlers*\n"
        "_(Refreshed with each session)_\n\n"
        + "\n".join(lines)
        + "\n\n💡 Select a brawler for a detailed build guide!"
    )
    await query.edit_message_text(
        text, parse_mode="Markdown", reply_markup=back_to_main_keyboard()
    )


async def handle_random_brawler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    try:
        brawlers = await api_service.get_all_brawlers()
    except Exception as exc:
        await query.edit_message_text(f"⚠️ Error: {exc}")
        return

    brawler = engine.get_random_brawler(brawlers)
    if not brawler:
        await query.edit_message_text("❌ No brawlers found.")
        return

    name = brawler.get("name", "Unknown")
    role = engine.classify_role(name)
    context.user_data["selected_brawler_id"] = brawler["id"]
    context.user_data["selected_brawler_name"] = name

    text = (
        f"🎲 *Random Brawler — {name}*\n"
        f"🎭 Role: *{role}*\n\n"
        "Here's your pick! Use the buttons to explore build, maps, and strategy."
    )
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=brawler_options_keyboard(brawler["id"]),
    )


# ---------------------------------------------------------------------------
# /meta and /random commands
# ---------------------------------------------------------------------------
async def meta_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        brawlers = await api_service.get_all_brawlers()
    except Exception as exc:
        await update.message.reply_text(f"⚠️ Error: {exc}")
        return

    top = engine.get_top_meta_brawlers(brawlers, count=5)
    lines = [f"{i}. 🦸 *{b['name']}* — {engine.classify_role(b['name'])}" for i, b in enumerate(top, 1)]
    text = "🏆 *Top Meta Brawlers*\n\n" + "\n".join(lines)
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=back_to_main_keyboard())


async def random_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        brawlers = await api_service.get_all_brawlers()
    except Exception as exc:
        await update.message.reply_text(f"⚠️ Error: {exc}")
        return

    brawler = engine.get_random_brawler(brawlers)
    if not brawler:
        await update.message.reply_text("❌ No brawlers found.")
        return

    name = brawler.get("name", "Unknown")
    context.user_data["selected_brawler_id"] = brawler["id"]
    context.user_data["selected_brawler_name"] = name
    text = (
        f"🎲 *Random Pick: {name}*\n"
        f"🎭 Role: *{engine.classify_role(name)}*\n\n"
        "Explore build, maps, and upgrade strategy!"
    )
    await update.message.reply_text(
        text, parse_mode="Markdown", reply_markup=brawler_options_keyboard(brawler["id"])
    )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
def register(application) -> None:
    """Register all handlers in this module."""
    # Command handlers
    application.add_handler(CommandHandler("meta", meta_command))
    application.add_handler(CommandHandler("random", random_command))

    # Callback query handlers
    application.add_handler(CallbackQueryHandler(handle_main_menu, pattern=r"^menu:main$"))
    application.add_handler(CallbackQueryHandler(show_brawler_list, pattern=r"^menu:select_brawler$"))
    application.add_handler(CallbackQueryHandler(handle_top_meta, pattern=r"^menu:top_meta$"))
    application.add_handler(CallbackQueryHandler(handle_random_brawler, pattern=r"^menu:random_brawler$"))
    application.add_handler(CallbackQueryHandler(handle_brawler_page, pattern=r"^brawler_page:\d+$"))
    application.add_handler(CallbackQueryHandler(handle_brawler_selected, pattern=r"^brawler:\d+$"))
    application.add_handler(CallbackQueryHandler(handle_build, pattern=r"^build:\d+$"))
    application.add_handler(CallbackQueryHandler(handle_maps, pattern=r"^maps:\d+$"))
