"""Command line for Pair Timer."""

from __future__ import annotations

import sys

from pair_timer import start_timebox


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args != ["start"]:
        print("usage: python -m pair_timer start", file=sys.stderr)
        return 2
    print(f"Timebox started (25m) ends {start_timebox()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
