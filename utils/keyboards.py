"""
utils/keyboards.py — Centralised InlineKeyboardMarkup factories.
"""

from __future__ import annotations

import math

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BRAWLERS_PER_ROW = 3   # Columns in the brawler grid


# ---------------------------------------------------------------------------
# Start / Main menu
# ---------------------------------------------------------------------------
def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🦸 Select Brawler", callback_data="menu:select_brawler")],
        [InlineKeyboardButton("🏆 Top Meta Builds", callback_data="menu:top_meta")],
        [InlineKeyboardButton("🎲 Random Brawler", callback_data="menu:random_brawler")],
    ])


# ---------------------------------------------------------------------------
# Brawler grid
# ---------------------------------------------------------------------------
def brawler_list_keyboard(
    brawlers: list[dict],
    page: int = 0,
    page_size: int = 24,
) -> InlineKeyboardMarkup:
    """
    Paginated inline keyboard with brawler names.
    callback_data format: brawler:<id>
    """
    total_pages = max(1, math.ceil(len(brawlers) / page_size))
    page = max(0, min(page, total_pages - 1))

    start = page * page_size
    page_brawlers = brawlers[start: start + page_size]

    # Build grid rows
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for i, b in enumerate(page_brawlers):
        row.append(
            InlineKeyboardButton(
                text=b.get("name", "?"),
                callback_data=f"brawler:{b['id']}",
            )
        )
        if len(row) == BRAWLERS_PER_ROW:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    # Pagination controls
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton("◀ Prev", callback_data=f"brawler_page:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton("Next ▶", callback_data=f"brawler_page:{page + 1}"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)


# ---------------------------------------------------------------------------
# Brawler detail options
# ---------------------------------------------------------------------------
def brawler_options_keyboard(brawler_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ Best Build", callback_data=f"build:{brawler_id}")],
        [InlineKeyboardButton("🗺️ Best Maps", callback_data=f"maps:{brawler_id}")],
        [InlineKeyboardButton("💰 Upgrade Strategy", callback_data=f"strategy:{brawler_id}")],
        [InlineKeyboardButton("◀ Back to Brawlers", callback_data="menu:select_brawler")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main")],
    ])


# ---------------------------------------------------------------------------
# After-strategy follow-up
# ---------------------------------------------------------------------------
def post_strategy_keyboard(brawler_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ Best Build", callback_data=f"build:{brawler_id}")],
        [InlineKeyboardButton("🗺️ Best Maps", callback_data=f"maps:{brawler_id}")],
        [InlineKeyboardButton("◀ Back to Brawler", callback_data=f"brawler:{brawler_id}")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main")],
    ])


# ---------------------------------------------------------------------------
# Cancel (used during coin input)
# ---------------------------------------------------------------------------
def cancel_keyboard(brawler_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ Cancel", callback_data=f"brawler:{brawler_id}")],
    ])


# ---------------------------------------------------------------------------
# Top meta / random
# ---------------------------------------------------------------------------
def back_to_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🦸 Select Brawler", callback_data="menu:select_brawler")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main")],
    ])
