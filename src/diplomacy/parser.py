"""Fetch and parse Backstabbr game state from the HTML page."""

from __future__ import annotations

import json
import re
from typing import Any, Optional

import httpx

from .models import (
    GameState,
    Order,
    Phase,
    PowerState,
    Unit,
    UnitType,
)

# All 34 standard Diplomacy supply centers (lowercase)
_ALL_SUPPLY_CENTERS: frozenset[str] = frozenset({
    # England
    "lon", "lvp", "edi",
    # France
    "par", "bre", "mar",
    # Germany
    "ber", "kie", "mun",
    # Italy
    "rom", "nap", "ven",
    # Austria
    "vie", "bud", "tri",
    # Russia
    "mos", "sev", "stp", "war",
    # Turkey
    "con", "ank", "smy",
    # Neutral
    "bel", "hol", "den", "nwy", "swe",
    "spa", "por", "tun",
    "ser", "gre", "bul", "rum",
})

# Maps Backstabbr stage → Phase, refined per season
_STAGE_TO_PHASE: dict[str, dict[str, Phase]] = {
    "Spring": {
        "ACTIVE": Phase.SPRING_MOVES,
        "NEEDS_RETREATS": Phase.SPRING_RETREATS,
    },
    "Fall": {
        "ACTIVE": Phase.FALL_MOVES,
        "NEEDS_RETREATS": Phase.FALL_RETREATS,
    },
    "Winter": {
        "ACTIVE": Phase.WINTER_ADJUSTMENTS,
        "NEEDS_BUILDS": Phase.WINTER_ADJUSTMENTS,
    },
}

_FALLBACK_STAGE: dict[str, Phase] = {
    "ACTIVE": Phase.SPRING_MOVES,
    "NEEDS_RETREATS": Phase.SPRING_RETREATS,
    "NEEDS_BUILDS": Phase.WINTER_ADJUSTMENTS,
    "COMPLETED": Phase.COMPLETED,
}


def _extract_balanced(html: str, start: int, open_char: str, close_char: str) -> str:
    """
    Extract a balanced-bracket literal starting at `start` in `html`.
    Handles nested brackets correctly.
    """
    depth = 0
    i = start
    in_string = False
    escape_next = False
    while i < len(html):
        ch = html[i]
        if escape_next:
            escape_next = False
        elif ch == "\\":
            escape_next = True
        elif ch == '"' and not escape_next:
            in_string = not in_string
        elif not in_string:
            if ch == open_char:
                depth += 1
            elif ch == close_char:
                depth -= 1
                if depth == 0:
                    return html[start : i + 1]
        i += 1
    return ""


def _extract_string_var(html: str, name: str) -> Optional[str]:
    match = re.search(
        rf"var\s+{re.escape(name)}\s*=\s*['\"]([^'\"]*)['\"]",
        html,
    )
    return match.group(1) if match else None


def _extract_object_var(html: str, name: str) -> Optional[dict]:
    m = re.search(rf"var\s+{re.escape(name)}\s*=\s*(\{{)", html)
    if not m:
        return None
    raw = _extract_balanced(html, m.start(1), "{", "}")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _extract_array_var(html: str, name: str) -> Optional[list]:
    m = re.search(rf"var\s+{re.escape(name)}\s*=\s*(\[)", html)
    if not m:
        return None
    raw = _extract_balanced(html, m.start(1), "[", "]")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _parse_unit_entry(territory: str, value: Any) -> Optional[Unit]:
    """
    Parse a single entry from unitsByPlayer.

    Backstabbr format:
      "Lon": "A"               — army in London
      "NTH": "F"               — fleet in North Sea
      "Stp": {"type": "F", "coast": "sc"}  — fleet in St. Pete (south coast)
    """
    if isinstance(value, str):
        utype = UnitType.FLEET if value.upper() == "F" else UnitType.ARMY
        return Unit(type=utype, territory=territory)
    if isinstance(value, dict):
        raw_type = value.get("type", "A")
        utype = UnitType.FLEET if raw_type.upper() == "F" else UnitType.ARMY
        coast = value.get("coast")
        ter = f"{territory}/{coast}" if coast else territory
        return Unit(type=utype, territory=ter)
    return None


def _parse_units_by_player(units_by_player: dict) -> dict[str, list[Unit]]:
    """
    Convert the unitsByPlayer dict to {power_name: [Unit, ...]}.

    Format: {"England": {"Bre": "A", "Lvp": "F", ...}, ...}
    """
    result: dict[str, list[Unit]] = {}
    for power, units_dict in units_by_player.items():
        if not isinstance(units_dict, dict):
            continue
        units: list[Unit] = []
        for territory, value in units_dict.items():
            unit = _parse_unit_entry(territory, value)
            if unit:
                units.append(unit)
        result[power] = units
    return result


def _parse_supply_centers(territories: dict) -> tuple[dict[str, list[str]], list[str]]:
    """
    Return (owned_scs_by_power, neutral_scs).

    Backstabbr's `territories` dict maps territory → owner for *all* SCs
    currently owned. Neutral SCs simply don't appear in the dict.
    """
    owned: dict[str, list[str]] = {}
    owned_set: set[str] = set()

    for territory, owner in territories.items():
        key = territory.lower()
        if key not in _ALL_SUPPLY_CENTERS:
            continue
        if owner:
            owned.setdefault(owner, []).append(territory)
            owned_set.add(key)

    neutral = [sc for sc in _ALL_SUPPLY_CENTERS if sc not in owned_set]
    return owned, neutral


def _parse_year_season(html: str) -> tuple[int, str]:
    """Extract year and season from the rendered page."""
    match = re.search(r"\b(Spring|Fall|Winter)\s+(\d{4})\b", html, re.IGNORECASE)
    if match:
        return int(match.group(2)), match.group(1).capitalize()
    return 1901, "Spring"


def _parse_game_name(html: str, game_id: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if match:
        title = re.sub(r"\s+", " ", match.group(1)).strip()
        # Strip "| Backstabbr" suffix
        title = re.sub(r"\s*[|–-]\s*Backstabbr.*$", "", title, flags=re.IGNORECASE)
        # Strip leading "Game:" prefix if present (Backstabbr sometimes includes it)
        title = re.sub(r"^Game:\s*", "", title, flags=re.IGNORECASE)
        return title.strip()
    return f"Game {game_id}"


def fetch_game(
    game_id: str,
    session_cookie: Optional[str] = None,
    timeout: float = 15.0,
) -> GameState:
    """
    Fetch and parse a Backstabbr game page.

    Args:
        game_id: Numeric Backstabbr game ID, slug (e.g. "Diplomacy/5161446015893504"),
                 or full backstabbr.com URL.
        session_cookie: Value of your `session` cookie from backstabbr.com.
                        Required for private or in-progress games. Find it in
                        browser DevTools → Application → Cookies.
        timeout: HTTP request timeout in seconds.

    Returns:
        A fully populated GameState.
    """
    game_id = game_id.strip().rstrip("/")
    game_id = re.sub(r"^https?://(?:www\.)?backstabbr\.com/game/", "", game_id)

    url = f"https://www.backstabbr.com/game/{game_id}"
    headers = {"User-Agent": "diplomacy-parser/0.1"}
    if session_cookie:
        headers["Cookie"] = f"session={session_cookie}"

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()

    return parse_html(response.text, game_id=game_id, game_url=url)


def parse_html(html: str, game_id: str = "", game_url: str = "") -> GameState:
    """
    Parse Backstabbr game state from raw HTML.

    Useful for testing against locally saved HTML files.
    """
    # ── Extract JS variables ─────────────────────────────────────────────
    units_by_player: dict = _extract_object_var(html, "unitsByPlayer") or {}
    territories: dict = _extract_object_var(html, "territories") or {}
    stage_str: str = _extract_string_var(html, "stage") or "UNKNOWN"
    orders_raw: dict = _extract_object_var(html, "orders") or {}
    retreat_options: dict = _extract_object_var(html, "retreatOptions") or {}
    buildable: list = _extract_array_var(html, "buildableTerritories") or []
    next_adj: Optional[str] = _extract_string_var(html, "nextAdjudicationTime")

    # ── Year / Season / Phase ────────────────────────────────────────────
    year, season = _parse_year_season(html)
    season_map = _STAGE_TO_PHASE.get(season, {})
    phase = season_map.get(stage_str) or _FALLBACK_STAGE.get(stage_str, Phase.UNKNOWN)

    # ── Parse structured data ─────────────────────────────────────────────
    units_by_power = _parse_units_by_player(units_by_player)
    owned_scs, neutral_scs = _parse_supply_centers(territories)

    # ── Assemble powers ───────────────────────────────────────────────────
    all_power_names: set[str] = (
        set(units_by_power.keys()) | set(owned_scs.keys()) | set(orders_raw.keys())
    )

    powers: dict[str, PowerState] = {}
    for power_name in all_power_names:
        # Parse orders (list of strings or dicts)
        orders: list[Order] = []
        raw_orders = orders_raw.get(power_name, [])
        if isinstance(raw_orders, list):
            for o in raw_orders:
                if isinstance(o, str):
                    orders.append(Order(unit="", order_text=o))
                elif isinstance(o, dict):
                    orders.append(Order(
                        unit=o.get("unit", ""),
                        order_text=o.get("order") or o.get("text") or str(o),
                    ))

        powers[power_name] = PowerState(
            name=power_name,
            units=units_by_power.get(power_name, []),
            supply_centers=owned_scs.get(power_name, []),
            orders=orders,
            has_submitted=bool(orders),
        )

    return GameState(
        game_id=game_id,
        game_name=_parse_game_name(html, game_id),
        year=year,
        phase=phase,
        raw_stage=stage_str,
        powers=powers,
        neutral_supply_centers=neutral_scs,
        retreat_options=retreat_options,
        buildable_territories=buildable,
        next_adjudication=next_adj,
        game_url=game_url,
    )
