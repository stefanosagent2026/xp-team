"""Start a 25-minute pair timebox."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

TIMEBOX_MINUTES = 25
SESSION_LOG = Path(".pair-timer") / "session.log"


def format_utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def start_timebox() -> str:
    """Record a live 25-minute timebox and return its UTC end time."""
    started = datetime.now(timezone.utc).replace(microsecond=0)
    ended = started + timedelta(minutes=TIMEBOX_MINUTES)
    SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SESSION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"start {format_utc(started)} {TIMEBOX_MINUTES} live\n")
    return format_utc(ended)
