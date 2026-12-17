"""Start a pair timebox of 1 to 50 minutes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

TIMEBOX_MINUTES = 25
MIN_TIMEBOX_MINUTES = 1
MAX_TIMEBOX_MINUTES = 50
SESSION_LOG = Path(".pair-timer") / "session.log"


class TimeboxRefused(Exception):
    """The requested timebox is longer than a sustainable pace."""


def format_utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def start_timebox(minutes: int = TIMEBOX_MINUTES) -> str:
    """Record a live timebox and return its UTC end time.

    Values outside 1 to 50 raise before the session log is created or appended.
    """
    if minutes > MAX_TIMEBOX_MINUTES:
        raise TimeboxRefused("refused: sustainable pace")
    if minutes < MIN_TIMEBOX_MINUTES:
        raise ValueError(
            f"error: minutes must be from {MIN_TIMEBOX_MINUTES} to {MAX_TIMEBOX_MINUTES}"
        )
    started = datetime.now(timezone.utc).replace(microsecond=0)
    ended = started + timedelta(minutes=minutes)
    SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SESSION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"start {format_utc(started)} {minutes} live\n")
    return format_utc(ended)
