"""Command line for Pair Timer."""

from __future__ import annotations

import sys

from pair_timer import TIMEBOX_MINUTES, TimeboxRefused, session_status, start_timebox, switch_role

USAGE = "usage: python -m pair_timer start [--minutes N] [--dry-run]"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["status"]:
        timeboxes, switches, open_live = session_status()
        print(f"timeboxes: {timeboxes}")
        print(f"switches: {switches}")
        print(f"open: {'yes' if open_live else 'no'}")
        return 0
    if args == ["switch"]:
        source, target = switch_role()
        print(f"switch: {source} -> {target}")
        return 0
    parsed = _parse_start(args)
    if parsed is None:
        print(USAGE, file=sys.stderr)
        return 2
    minutes_text, dry_run = parsed
    minutes = TIMEBOX_MINUTES
    if minutes_text is not None:
        try:
            minutes = int(minutes_text)
        except ValueError:
            print("error: --minutes must be an integer", file=sys.stderr)
            return 2
    try:
        ended = start_timebox(minutes, dry_run)
    except TimeboxRefused as refused:
        print(refused, file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print(f"Timebox started ({minutes}m) ends {ended}")
    return 0


def _parse_start(args: list[str]) -> tuple[str | None, bool] | None:
    if not args or args[0] != "start":
        return None
    minutes_text: str | None = None
    saw_minutes = False
    dry_run = False
    index = 1
    while index < len(args):
        token = args[index]
        if token == "--dry-run":
            if dry_run:
                return None
            dry_run = True
            index += 1
            continue
        if token == "--minutes":
            if saw_minutes or index + 1 >= len(args):
                return None
            saw_minutes = True
            minutes_text = args[index + 1]
            index += 2
            continue
        return None
    return minutes_text, dry_run


if __name__ == "__main__":
    raise SystemExit(main())
