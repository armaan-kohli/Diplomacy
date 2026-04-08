"""Rich terminal display for Diplomacy game state."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text
from rich.columns import Columns

from .models import GameState, Phase, UnitType, TERRITORY_NAMES

console = Console()

# ANSI-style power colours for the terminal
_POWER_COLOURS: dict[str, str] = {
    "Austria": "red",
    "England": "bright_blue",
    "France": "blue",
    "Germany": "white",
    "Italy": "green",
    "Russia": "bright_white",
    "Turkey": "yellow",
}


def _power_colour(power: str) -> str:
    return _POWER_COLOURS.get(power, "cyan")


def _sc_bar(count: int, total: int = 34, width: int = 18) -> str:
    filled = round(count / total * width) if total else 0
    return "█" * filled + "░" * (width - filled)


def print_game_state(state: GameState) -> None:
    """Render a full game state summary to the terminal."""
    _print_header(state)
    _print_standings(state)
    _print_units(state)

    if state.phase in (Phase.SPRING_RETREATS, Phase.FALL_RETREATS) and state.retreat_options:
        _print_retreats(state)

    if state.phase == Phase.WINTER_ADJUSTMENTS and state.buildable_territories:
        _print_builds(state)

    if any(p.orders for p in state.powers.values()):
        _print_orders(state)


def _print_header(state: GameState) -> None:
    title = Text(state.game_name, style="bold")
    subtitle_parts = [f"[dim]{state.phase.value}  ·  {state.year}[/dim]"]
    if state.next_adjudication:
        subtitle_parts.append(f"[dim]Next adjudication: {state.next_adjudication}[/dim]")
    if state.game_url:
        subtitle_parts.append(f"[dim link={state.game_url}]{state.game_url}[/dim link]")

    console.print()
    console.print(Panel(
        "\n".join(subtitle_parts),
        title=title,
        border_style="dim",
        expand=False,
    ))


def _print_standings(state: GameState) -> None:
    table = Table(
        title="Standings",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold",
        expand=False,
    )
    table.add_column("Power", style="bold", min_width=10)
    table.add_column("SC", justify="right", min_width=3)
    table.add_column("Units", justify="right", min_width=5)
    table.add_column("Balance", justify="right", min_width=7)
    table.add_column("Supply Centers", min_width=20)

    sorted_powers = sorted(
        state.powers.values(),
        key=lambda p: p.supply_center_count,
        reverse=True,
    )

    for power in sorted_powers:
        colour = _power_colour(power.name)
        balance = power.supply_center_count - power.unit_count
        balance_str = f"+{balance}" if balance > 0 else str(balance)
        balance_style = "green" if balance > 0 else ("red" if balance < 0 else "dim")

        sc_names = ", ".join(
            TERRITORY_NAMES.get(sc.lower(), sc) for sc in sorted(power.supply_centers)
        )

        table.add_row(
            f"[{colour}]{power.name}[/{colour}]",
            str(power.supply_center_count),
            str(power.unit_count),
            f"[{balance_style}]{balance_str}[/{balance_style}]",
            sc_names or "[dim]—[/dim]",
        )

    if state.neutral_supply_centers:
        neutral_names = ", ".join(
            TERRITORY_NAMES.get(sc.lower(), sc)
            for sc in sorted(state.neutral_supply_centers)
        )
        table.add_row(
            "[dim]Neutral[/dim]",
            str(len(state.neutral_supply_centers)),
            "—",
            "—",
            neutral_names,
        )

    console.print(table)


def _print_units(state: GameState) -> None:
    table = Table(
        title="Unit Positions",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold",
        expand=False,
    )
    table.add_column("Power", style="bold", min_width=10)
    table.add_column("Armies", min_width=30)
    table.add_column("Fleets", min_width=30)

    for power in sorted(state.powers.values(), key=lambda p: p.name):
        if power.is_eliminated:
            continue
        colour = _power_colour(power.name)
        armies = [str(u) for u in power.units if u.type == UnitType.ARMY]
        fleets = [str(u) for u in power.units if u.type == UnitType.FLEET]

        table.add_row(
            f"[{colour}]{power.name}[/{colour}]",
            ", ".join(armies) or "[dim]—[/dim]",
            ", ".join(fleets) or "[dim]—[/dim]",
        )

    console.print(table)


def _print_orders(state: GameState) -> None:
    table = Table(
        title="Orders",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold",
        expand=False,
    )
    table.add_column("Power", style="bold", min_width=10)
    table.add_column("Submitted", justify="center", min_width=9)
    table.add_column("Orders", min_width=40)

    for power in sorted(state.powers.values(), key=lambda p: p.name):
        if not power.units:
            continue
        colour = _power_colour(power.name)
        submitted = "[green]Yes[/green]" if power.has_submitted else "[red]No[/red]"
        order_strs = "\n".join(str(o) for o in power.orders) or "[dim]—[/dim]"

        table.add_row(
            f"[{colour}]{power.name}[/{colour}]",
            submitted,
            order_strs,
        )

    console.print(table)


def _print_retreats(state: GameState) -> None:
    table = Table(
        title="Retreat Options",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold",
    )
    table.add_column("Unit", min_width=15)
    table.add_column("Can Retreat To", min_width=40)

    for territory, options in sorted(state.retreat_options.items()):
        dest = ", ".join(
            TERRITORY_NAMES.get(t.lower(), t) for t in options
        ) or "[dim]Disband only[/dim]"
        table.add_row(
            TERRITORY_NAMES.get(territory.lower(), territory),
            dest,
        )

    console.print(table)


def _print_builds(state: GameState) -> None:
    names = ", ".join(
        TERRITORY_NAMES.get(t.lower(), t) for t in sorted(state.buildable_territories)
    )
    console.print(Panel(
        names or "[dim]None[/dim]",
        title="[bold]Buildable Home Supply Centers[/bold]",
        border_style="dim",
        expand=False,
    ))
