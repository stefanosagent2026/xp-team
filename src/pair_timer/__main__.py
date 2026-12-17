"""Command line for Pair Timer."""

from __future__ import annotations

import sys

from pair_timer import TIMEBOX_MINUTES, TimeboxRefused, start_timebox


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != "start" or not _minutes_flag(args[1:]):
        print("usage: python -m pair_timer start [--minutes N]", file=sys.stderr)
        return 2
    minutes = TIMEBOX_MINUTES
    if len(args) == 3:
        try:
            minutes = int(args[2])
        except ValueError:
            print("error: --minutes must be an integer", file=sys.stderr)
            return 2
    try:
        ended = start_timebox(minutes)
    except TimeboxRefused as refused:
        print(refused, file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print(f"Timebox started ({minutes}m) ends {ended}")
    return 0


def _minutes_flag(rest: list[str]) -> bool:
    return rest == [] or (len(rest) == 2 and rest[0] == "--minutes")


if __name__ == "__main__":
    raise SystemExit(main())
