"""
Format a GameState as a compact, structured text block suitable for pasting
into an AI assistant prompt (Claude, GPT-4, etc.).

Aims for:
  - High information density with minimal tokens
  - Unambiguous notation (standard Diplomacy abbreviations)
  - Clear section headers so the AI can locate specific facts quickly
"""

from __future__ import annotations

from .models import GameState, Phase, UnitType, TERRITORY_NAMES


def _ter(code: str) -> str:
    """Return a short title-cased territory abbreviation (3 chars)."""
    return code.upper()


def format_for_ai(state: GameState) -> str:
    """Return a text representation of game state optimised for AI prompts."""
    sections: list[str] = []

    # ── Header ─────────────────────────────────────────────────────────────
    sections.append(_header(state))

    # ── Standings ──────────────────────────────────────────────────────────
    sections.append(_standings(state))

    # ── Unit positions ─────────────────────────────────────────────────────
    sections.append(_units(state))

    # ── Retreat context ─────────────────────────────────────────────────────
    if state.phase in (Phase.SPRING_RETREATS, Phase.FALL_RETREATS) and state.retreat_options:
        sections.append(_retreats(state))

    # ── Build context ───────────────────────────────────────────────────────
    if state.phase == Phase.WINTER_ADJUSTMENTS:
        sections.append(_builds(state))

    # ── Orders (if visible) ─────────────────────────────────────────────────
    if any(p.orders for p in state.powers.values()):
        sections.append(_orders(state))

    # ── Neutral SCs ─────────────────────────────────────────────────────────
    if state.neutral_supply_centers:
        sections.append(_neutral_scs(state))

    return "\n\n".join(sections)


# ── Section formatters ───────────────────────────────────────────────────────


def _header(state: GameState) -> str:
    lines = [
        f"# Diplomacy Game State",
        f"Game: {state.game_name}",
        f"Phase: {state.phase.value}, {state.year}",
        f"Stage (raw): {state.raw_stage}",
    ]
    if state.game_url:
        lines.append(f"URL: {state.game_url}")
    if state.next_adjudication:
        lines.append(f"Next adjudication: {state.next_adjudication}")
    return "\n".join(lines)


def _standings(state: GameState) -> str:
    lines = ["## Standings (Supply Centers / Units)"]
    sorted_powers = sorted(
        state.powers.values(),
        key=lambda p: p.supply_center_count,
        reverse=True,
    )
    for p in sorted_powers:
        balance = p.supply_center_count - p.unit_count
        bal_str = f"+{balance}" if balance > 0 else str(balance)
        sc_list = ", ".join(_ter(sc) for sc in sorted(p.supply_centers))
        status = " [ELIMINATED]" if p.is_eliminated else ""
        lines.append(
            f"  {p.name}: {p.supply_center_count} SC / {p.unit_count} units "
            f"(balance {bal_str}){status}"
        )
        if sc_list:
            lines.append(f"    SCs: {sc_list}")

    if state.neutral_supply_centers:
        lines.append(
            f"  Neutral: {len(state.neutral_supply_centers)} SC — "
            + ", ".join(_ter(sc) for sc in sorted(state.neutral_supply_centers))
        )
    return "\n".join(lines)


def _units(state: GameState) -> str:
    lines = ["## Unit Positions"]
    for power_name in sorted(state.powers):
        p = state.powers[power_name]
        if p.is_eliminated:
            lines.append(f"  {power_name}: [no units — eliminated]")
            continue
        unit_strs = []
        for u in sorted(p.units, key=lambda u: u.territory):
            prefix = "A" if u.type == UnitType.ARMY else "F"
            unit_strs.append(f"{prefix} {_ter(u.territory)}")
        lines.append(f"  {power_name}: {', '.join(unit_strs)}")
    return "\n".join(lines)


def _retreats(state: GameState) -> str:
    lines = ["## Retreat Options"]
    lines.append("Units that must retreat (dislodged this turn):")
    for territory, options in sorted(state.retreat_options.items()):
        dest = ", ".join(_ter(t) for t in options) if options else "disband only"
        lines.append(f"  Unit in {_ter(territory)} → {dest}")
    return "\n".join(lines)


def _builds(state: GameState) -> str:
    lines = ["## Winter Adjustments"]
    for power_name in sorted(state.powers):
        p = state.powers[power_name]
        if p.is_eliminated:
            continue
        balance = p.supply_center_count - p.unit_count
        if balance > 0:
            lines.append(f"  {power_name}: BUILD {balance} unit(s)")
        elif balance < 0:
            lines.append(f"  {power_name}: DISBAND {abs(balance)} unit(s)")
        else:
            lines.append(f"  {power_name}: no adjustment needed")

    if state.buildable_territories:
        lines.append(
            "Buildable home SCs: "
            + ", ".join(_ter(t) for t in sorted(state.buildable_territories))
        )
    return "\n".join(lines)


def _orders(state: GameState) -> str:
    lines = ["## Submitted Orders"]
    for power_name in sorted(state.powers):
        p = state.powers[power_name]
        if not p.units:
            continue
        submitted = "YES" if p.has_submitted else "NO"
        lines.append(f"  {power_name} (submitted: {submitted}):")
        if p.orders:
            for o in p.orders:
                lines.append(f"    {o.order_text}")
        else:
            lines.append("    [orders not visible]")
    return "\n".join(lines)


def _neutral_scs(state: GameState) -> str:
    scs = ", ".join(_ter(sc) for sc in sorted(state.neutral_supply_centers))
    return f"## Neutral Supply Centers\n  {scs}"
