# Diplomacy Backstabbr Parser

Parse and display game state from [Backstabbr](https://www.backstabbr.com) Diplomacy games — for terminal display or feeding to an AI assistant.

## Installation

Requires Python 3.9+ and a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Quick Start

Find your game ID in the Backstabbr URL:

```
https://www.backstabbr.com/game/Diplomacy/5161446015893504
                                           ^^^^^^^^^^^^^^^^
                                           this is your game ID
```

Then run:

```bash
# Rich terminal display
diplomacy 5161446015893504

# Compact text output for pasting into an AI assistant
diplomacy 5161446015893504 --ai
```

## Session Cookie (Required for Private Games)

Completed public games work without authentication. For **private or in-progress games**, you need to provide your Backstabbr session cookie.

**How to get it:**

1. Log in to backstabbr.com in your browser
2. Open DevTools (`Cmd+Option+I` on Mac, `F12` on Windows)
3. Go to **Application** → **Cookies** → `https://www.backstabbr.com`
4. Copy the value of the `session` cookie

Then pass it with `--cookie`:

```bash
diplomacy 5161446015893504 --cookie "your_session_cookie_value"
```

> The cookie value is a long string — paste it exactly as-is.

## All CLI Options

```
diplomacy <game_id> [--cookie SESSION] [--ai] [--timeout SECONDS]

Arguments:
  game_id           Backstabbr game ID, URL slug, or full URL

Options:
  --cookie SESSION  Session cookie for private/in-progress games
  --ai              Print AI-optimised text instead of terminal display
  --timeout SECS    HTTP request timeout (default: 15s)
```

The `game_id` argument is flexible — all of these work:

```bash
diplomacy 5161446015893504
diplomacy Diplomacy/5161446015893504
diplomacy https://www.backstabbr.com/game/Diplomacy/5161446015893504
```

## Using as a Python Library

```python
from diplomacy import fetch_game, print_game_state, format_for_ai

state = fetch_game("5161446015893504", session_cookie="...")

# Rich terminal display
print_game_state(state)

# AI-ready text block
text = format_for_ai(state)
print(text)
```

### The `GameState` Object

```python
state.game_name          # str: "Diplomacy"
state.year               # int: 1907
state.phase              # Phase: Phase.SPRING_RETREATS
state.raw_stage          # str: "NEEDS_RETREATS" (Backstabbr's internal value)

state.powers             # dict[str, PowerState]
state.neutral_supply_centers  # list[str]: unowned SC abbreviations
state.retreat_options    # dict[str, list[str]]: territory → valid retreat destinations
state.buildable_territories   # list[str]: home SCs available to build in
state.next_adjudication  # str | None: timestamp of next adjudication
```

### The `PowerState` Object

```python
power = state.powers["Germany"]

power.name               # str: "Germany"
power.units              # list[Unit]
power.supply_centers     # list[str]: SC abbreviations this power owns
power.orders             # list[Order]: submitted orders (empty if not visible)
power.has_submitted      # bool: whether orders have been submitted
power.unit_count         # int
power.supply_center_count  # int
power.is_eliminated      # bool: True if 0 units and 0 SCs
```

### Parsing a Local HTML File

Useful for testing without making network requests:

```python
from diplomacy import parse_html

with open("saved_game.html") as f:
    html = f.read()

state = parse_html(html, game_id="my-test-game")
```

## What Gets Parsed

| Data | Source | Notes |
|---|---|---|
| Unit positions | `unitsByPlayer` JS var | Armies and fleets with coast variants |
| Supply center ownership | `territories` JS var | All 34 standard SCs |
| Phase and year | Page text + `stage` JS var | Spring/Fall/Winter × Moves/Retreats/Adjustments |
| Retreat options | `retreatOptions` JS var | Only populated during retreat phases |
| Build availability | `buildableTerritories` JS var | Only populated during Winter Adjustments |
| Submitted orders | `orders` JS var | Only visible to the game's players |
| Next adjudication time | `nextAdjudicationTime` JS var | When the next phase resolves |

All of this data is embedded directly in the Backstabbr page HTML — there is no separate API.

## AI Output Format

The `--ai` flag (or `format_for_ai(state)`) produces a structured plain-text block using standard Diplomacy 3-letter territory abbreviations to minimise token usage:

```
# Diplomacy Game State
Game: Diplomacy
Phase: Spring Retreats, 1907
Stage (raw): NEEDS_RETREATS

## Standings (Supply Centers / Units)
  Germany: 10 SC / 10 units (balance 0)
    SCs: BER, DEN, HOL, KIE, MAR, MUN, POR, SPA, STP, SWE
  ...

## Unit Positions
  England: A BRE, A BUR, A GAS, F LYO, F LVP, F NAF, F TUN, F WES
  Germany: F BOT, A BER, A MAR, A MUN, A PIE, A PRU, A SIL, A SPA, F STP/SC, A TYR
  ...
```

Paste this directly into any AI assistant prompt. It contains everything needed to analyse the position, suggest orders, or discuss strategy.
