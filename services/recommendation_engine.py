"""
services/recommendation_engine.py
Smart upgrade strategy and build recommendation logic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Brawler role classification
# Sourced from common community meta knowledge; extend as needed.
# ---------------------------------------------------------------------------
_ROLE_MAP: dict[str, str] = {
    # Tanks
    "el primo": "Tank", "bull": "Tank", "bibi": "Tank", "frank": "Tank",
    "darryl": "Tank", "jacky": "Tank", "rosa": "Tank", "ash": "Tank",
    "sam": "Tank", "otis": "Tank",

    # Damage Dealers / Fighters
    "shelly": "Damage Dealer", "colt": "Damage Dealer", "8-bit": "Damage Dealer",
    "brock": "Damage Dealer", "rico": "Damage Dealer", "dynamike": "Damage Dealer",
    "tick": "Damage Dealer", "penny": "Damage Dealer", "barley": "Damage Dealer",
    "sprout": "Damage Dealer", "grom": "Damage Dealer", "lola": "Damage Dealer",
    "buzz": "Damage Dealer", "fang": "Damage Dealer", "stu": "Damage Dealer",
    "squeak": "Damage Dealer", "chester": "Damage Dealer", "mandy": "Damage Dealer",

    # Snipers / Long-range
    "piper": "Sniper", "belle": "Sniper", "nani": "Sniper", "bea": "Sniper",
    "byron": "Sniper", "eve": "Sniper",

    # Supports / Healers
    "poco": "Support", "gene": "Support", "max": "Support", "mr. p": "Support",
    "sandy": "Support", "ruffs": "Support", "lou": "Support", "janet": "Support",

    # Assassins
    "mortis": "Assassin", "leon": "Assassin", "crow": "Assassin",
    "edgar": "Assassin", "colette": "Assassin", "gray": "Assassin",

    # Controllers
    "spike": "Controller", "emz": "Controller", "gale": "Controller",
    "surge": "Controller", "meg": "Controller", "bonnie": "Controller",
    "willow": "Controller", "kit": "Controller",

    # Throwers
    "barley": "Thrower", "dynamike": "Thrower", "tick": "Thrower",
    "sprout": "Thrower", "grom": "Thrower",
}

_ROLE_TIPS: dict[str, str] = {
    "Tank": (
        "🛡️ *Tanks* are front-line brawlers that absorb damage. "
        "Prioritise **health-boosting Gears** (Health Gear) and the gadget that "
        "gives repositioning or healing. "
        "Star Powers that increase survivability come before offensive ones."
    ),
    "Damage Dealer": (
        "⚔️ *Damage Dealers* thrive on burst output. "
        "Prioritise the **offensive Star Power** first, then Damage Gear for extra "
        "chip damage. Gadgets that reload or deal extra burst are critical."
    ),
    "Sniper": (
        "🎯 *Snipers* rely on positioning and one-shot potential. "
        "Push **power level to 9** before investing in Star Powers so base "
        "damage is maximised. Shield Gear helps in close encounters."
    ),
    "Support": (
        "💚 *Supports* keep the team alive. "
        "Gadgets that enhance healing are top priority. "
        "Vision Gear can be strong in bush-heavy maps."
    ),
    "Assassin": (
        "🗡️ *Assassins* need mobility. "
        "Always prioritise the **speed Star Power** or dash gadget. "
        "Gadget spam is often more impactful than raw power levels for assassins."
    ),
    "Controller": (
        "🔮 *Controllers* lock down areas. "
        "Area-denial gadgets are essential — unlock them first. "
        "Damage Gear amplifies their zone-control pressure."
    ),
    "Thrower": (
        "💣 *Throwers* dominate enclosed maps. "
        "Prioritise **reload-speed Gear** or Gadget that adds more bombs. "
        "Star Powers that reduce cool-down come next."
    ),
}

# Power-level coin costs (cumulative from L1)
# Official costs: 1→20, 20→35, 35→75, 75→140, 140→290, 290→480, 480→800, 800→1250, 1250→1875
_POWER_LEVEL_COINS: dict[int, int] = {
    1: 0,
    2: 20,
    3: 55,
    4: 130,
    5: 270,
    6: 560,
    7: 1040,
    8: 1840,
    9: 3090,
    10: 4965,   # needs Power Points too; coins only shown for strategy
    11: 7465,   # max level — needs Star Drops / Power Points
}

# ---------------------------------------------------------------------------
# Coin thresholds for strategy tiers
# ---------------------------------------------------------------------------
TIER_BUDGET = 1_000
TIER_MID = 3_000
TIER_FULL = 7_500


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------
@dataclass
class BuildRecommendation:
    star_power: str
    gadget: str
    gears: list[str]
    notes: str


@dataclass
class UpgradeStrategy:
    coins: int
    recommended_level: int
    tier_label: str
    priority_order: list[str]
    budget_notes: str
    role: str
    role_tip: str
    build: BuildRecommendation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def classify_role(brawler_name: str) -> str:
    """Return the role for a brawler name, defaulting to 'Damage Dealer'."""
    return _ROLE_MAP.get(brawler_name.lower(), "Damage Dealer")


def _recommended_power_level(coins: int) -> int:
    """Return the highest power level reachable with given coins."""
    best = 1
    for lvl, cost in _POWER_LEVEL_COINS.items():
        if coins >= cost:
            best = lvl
    return min(best, 11)


def _pick_star_power(star_powers: list[dict]) -> str:
    if not star_powers:
        return "None available yet (unlock at Power 9)"
    # Default: first star power; real meta picks would require live tier-list data
    return star_powers[0].get("name", "First Star Power")


def _pick_gadget(gadgets: list[dict]) -> str:
    if not gadgets:
        return "None available yet (unlock at Power 7)"
    return gadgets[0].get("name", "First Gadget")


def _gears_for_role(role: str) -> list[str]:
    gear_map = {
        "Tank": ["Health Gear", "Shield Gear"],
        "Damage Dealer": ["Damage Gear", "Speed Gear"],
        "Sniper": ["Shield Gear", "Vision Gear"],
        "Support": ["Health Gear", "Vision Gear"],
        "Assassin": ["Speed Gear", "Gadget Charge Gear"],
        "Controller": ["Damage Gear", "Shield Gear"],
        "Thrower": ["Gadget Charge Gear", "Health Gear"],
    }
    return gear_map.get(role, ["Damage Gear", "Health Gear"])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def build_upgrade_strategy(brawler: dict, coins: int) -> UpgradeStrategy:
    """
    Generate a full UpgradeStrategy for a brawler given the player's coin count.
    """
    name: str = brawler.get("name", "Unknown")
    star_powers: list[dict] = brawler.get("starPowers", [])
    gadgets: list[dict] = brawler.get("gadgets", [])

    role = classify_role(name)
    role_tip = _ROLE_TIPS.get(role, "")

    rec_level = _recommended_power_level(coins)

    # Tier classification
    if coins < TIER_BUDGET:
        tier_label = "🟡 Budget"
        priority_order = [
            "1️⃣  Push Power Level to 6 (costs ~560 coins)",
            "2️⃣  Unlock first Gadget at Power 7",
            "3️⃣  Save remaining coins for Power 8",
        ]
        budget_notes = (
            "You have limited coins. Focus on reaching **Power 6–7** first. "
            "Don't spend on Gears yet — raw stats matter more at lower levels."
        )
    elif coins < TIER_MID:
        tier_label = "🟠 Mid-Tier"
        priority_order = [
            "1️⃣  Push Power Level to 8–9",
            "2️⃣  Unlock Gadget (Power 7 unlock)",
            "3️⃣  Unlock Star Power (Power 9 unlock) if coins allow",
            "4️⃣  Consider first Gear at Power 11",
        ]
        budget_notes = (
            "Good coin pool! Aim for **Power 8–9**. "
            "Unlocking the Gadget is critical at this stage. "
            "Sit on the remaining coins until Power 9 unlocks the first Star Power."
        )
    elif coins < TIER_FULL:
        tier_label = "🟢 Full Build"
        priority_order = [
            "1️⃣  Push to Power 10–11 (max stats)",
            "2️⃣  Unlock both Gadgets",
            "3️⃣  Unlock both Star Powers",
            "4️⃣  Equip 2 Gears (role-optimised)",
        ]
        budget_notes = (
            "You have enough for a **near-complete build**! "
            "Max the power level, then pick role-optimal Gears. "
            "Prioritise the meta Star Power based on your game mode."
        )
    else:
        tier_label = "💎 Max Build"
        priority_order = [
            "1️⃣  Push to Power 11 (max)",
            "2️⃣  Unlock ALL Gadgets & Star Powers",
            "3️⃣  Equip 2 best Gears",
            "4️⃣  Bank leftover coins for next brawler",
        ]
        budget_notes = (
            "You can build **fully**! Max everything and start saving "
            "for the next brawler. Consider spending extra on Hypercharge if available."
        )

    build = BuildRecommendation(
        star_power=_pick_star_power(star_powers),
        gadget=_pick_gadget(gadgets),
        gears=_gears_for_role(role),
        notes=(
            f"Meta pick for **{name}** — adapt based on your team composition "
            "and the active map mode."
        ),
    )

    return UpgradeStrategy(
        coins=coins,
        recommended_level=rec_level,
        tier_label=tier_label,
        priority_order=priority_order,
        budget_notes=budget_notes,
        role=role,
        role_tip=role_tip,
        build=build,
    )


def get_best_maps(brawler: dict) -> list[str]:
    """
    Return a curated list of map-type recommendations for the brawler's role.
    (Live map data would require a third-party tier list API.)
    """
    role = classify_role(brawler.get("name", ""))
    map_suggestions: dict[str, list[str]] = {
        "Tank": [
            "🗺️ Showdown — Close-quarters maps (bushes/tight corridors)",
            "🗺️ Brawl Ball — Push & defend near goal",
            "🗺️ Heist — Safe rushing",
        ],
        "Damage Dealer": [
            "🗺️ Gem Grab — Mid-lane control",
            "🗺️ Bounty — Open-sight-line maps",
            "🗺️ Hot Zone — Hold zones with burst damage",
        ],
        "Sniper": [
            "🗺️ Bounty — Long straight corridors",
            "🗺️ Hot Zone — Cross-map picks",
            "🗺️ Gem Grab — Defensive sniper position",
        ],
        "Support": [
            "🗺️ Gem Grab — Keep gem carrier alive",
            "🗺️ Brawl Ball — Heal striker / blocker",
            "🗺️ Hot Zone — Zone sustain",
        ],
        "Assassin": [
            "🗺️ Showdown — 1-v-1 bush diving",
            "🗺️ Brawl Ball — Fast goal rushes",
            "🗺️ Gem Grab — Pick off gem carrier",
        ],
        "Controller": [
            "🗺️ Hot Zone — Area denial",
            "🗺️ Siege — IKE defence",
            "🗺️ Gem Grab — Central control",
        ],
        "Thrower": [
            "🗺️ Heist — Safe damage from walls",
            "🗺️ Gem Grab — Lane harassment",
            "🗺️ Hot Zone — Indirect zone damage",
        ],
    }
    return map_suggestions.get(role, ["🗺️ Works in most modes — adapt to team comp"])


def get_build_info(brawler: dict) -> dict:
    """Return the best build dict for a brawler."""
    star_powers = brawler.get("starPowers", [])
    gadgets = brawler.get("gadgets", [])
    role = classify_role(brawler.get("name", ""))

    return {
        "star_power": _pick_star_power(star_powers),
        "gadget": _pick_gadget(gadgets),
        "gears": _gears_for_role(role),
        "role": role,
        "role_tip": _ROLE_TIPS.get(role, ""),
    }


def get_top_meta_brawlers(all_brawlers: list[dict], count: int = 5) -> list[dict]:
    """
    Return a pseudo-random 'top meta' selection.
    In production, integrate a tier-list API (e.g. brawlify.com) for live meta.
    """
    import random
    sample = random.sample(all_brawlers, min(count, len(all_brawlers)))
    return sample


def get_random_brawler(all_brawlers: list[dict]) -> dict | None:
    """Return a random brawler."""
    import random
    return random.choice(all_brawlers) if all_brawlers else None
