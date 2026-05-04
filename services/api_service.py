"""
services/api_service.py — Async Brawl Stars API client with TTL cache.
"""

import asyncio
import logging
import time
from typing import Any

import aiohttp

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import BS_API_BASE_URL, BS_API_TOKEN, CACHE_TTL_SECONDS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory TTL cache (simple, no external dependency)
# ---------------------------------------------------------------------------
_cache: dict[str, tuple[Any, float]] = {}  # key → (data, expiry_timestamp)
_cache_lock = asyncio.Lock()


async def _get_cached(key: str) -> Any | None:
    async with _cache_lock:
        entry = _cache.get(key)
        if entry and time.monotonic() < entry[1]:
            return entry[0]
        return None


async def _set_cached(key: str, value: Any) -> None:
    async with _cache_lock:
        _cache[key] = (value, time.monotonic() + CACHE_TTL_SECONDS)


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------
def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {BS_API_TOKEN}",
        "Accept": "application/json",
    }


async def _get(endpoint: str, params: dict | None = None) -> dict:
    """Make a GET request and return parsed JSON."""
    url = f"{BS_API_BASE_URL}{endpoint}"
    timeout = aiohttp.ClientTimeout(total=10)
    try:
        async with aiohttp.ClientSession(headers=_headers(), timeout=timeout) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    return await resp.json()
                if resp.status == 403:
                    raise PermissionError("Invalid or expired Brawl Stars API token.")
                if resp.status == 404:
                    raise LookupError(f"Resource not found: {url}")
                if resp.status == 429:
                    raise ConnectionError("Brawl Stars API rate limit exceeded. Try again later.")
                resp.raise_for_status()
    except aiohttp.ClientConnectorError as exc:
        raise ConnectionError(f"Cannot connect to Brawl Stars API: {exc}") from exc
    except asyncio.TimeoutError as exc:
        raise TimeoutError("Brawl Stars API request timed out.") from exc


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
async def get_all_brawlers() -> list[dict]:
    """
    Return a list of all brawler dicts, served from cache when fresh.

    Each dict contains at minimum:
        id, name, starPowers (list), gadgets (list)
    """
    cache_key = "all_brawlers"
    cached = await _get_cached(cache_key)
    if cached is not None:
        logger.debug("Serving brawlers from cache.")
        return cached

    logger.info("Fetching brawler list from Brawl Stars API…")
    data = await _get("/brawlers")
    brawlers: list[dict] = data.get("items", [])

    # Sort alphabetically for consistent keyboard layout
    brawlers.sort(key=lambda b: b.get("name", ""))

    await _set_cached(cache_key, brawlers)
    logger.info("Cached %d brawlers.", len(brawlers))
    return brawlers


async def get_brawler_by_id(brawler_id: int) -> dict | None:
    """Return a single brawler dict by numeric ID, or None if not found."""
    brawlers = await get_all_brawlers()
    for b in brawlers:
        if b.get("id") == brawler_id:
            return b
    return None


async def get_brawler_by_name(name: str) -> dict | None:
    """Case-insensitive name lookup."""
    brawlers = await get_all_brawlers()
    name_lower = name.lower()
    for b in brawlers:
        if b.get("name", "").lower() == name_lower:
            return b
    return None


def invalidate_cache() -> None:
    """Flush the entire in-memory cache (useful for testing or admin commands)."""
    _cache.clear()
    logger.info("API cache cleared.")
