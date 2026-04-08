"""Command-line interface for the Backstabbr game state parser."""

from __future__ import annotations

import argparse
import sys

from .parser import fetch_game
from .display import print_game_state
from .ai_formatter import format_for_ai


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="diplomacy",
        description="Parse and display a Backstabbr Diplomacy game state.",
    )
    parser.add_argument(
        "game_id",
        help=(
            "Backstabbr game ID or URL segment. "
            "Accepts numeric ID (e.g. 5161446015893504), "
            "slug (e.g. Diplomacy/5161446015893504), "
            "or full URL."
        ),
    )
    parser.add_argument(
        "--cookie",
        metavar="SESSION",
        default=None,
        help=(
            "Value of your backstabbr.com `session` cookie. "
            "Required for private or in-progress games. "
            "Find it in your browser's DevTools → Application → Cookies."
        ),
    )
    parser.add_argument(
        "--ai",
        action="store_true",
        help="Print AI-optimised text output instead of the rich terminal display.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        metavar="SECONDS",
        help="HTTP request timeout (default: 15s).",
    )

    args = parser.parse_args()

    try:
        state = fetch_game(
            game_id=args.game_id,
            session_cookie=args.cookie,
            timeout=args.timeout,
        )
    except Exception as exc:
        print(f"Error fetching game: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.ai:
        print(format_for_ai(state))
    else:
        print_game_state(state)
