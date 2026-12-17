"""Start a pair timebox, record who is driving, and report session counts."""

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


def start_timebox(minutes: int = TIMEBOX_MINUTES, dry_run: bool = False) -> str:
    """Record a timebox and return its UTC end time.

    Values outside 1 to 50 raise before the session log is created or appended.
    A dry run writes ``dry-run`` and does not sleep. A live start still writes ``live``.
    """
    if minutes > MAX_TIMEBOX_MINUTES:
        raise TimeboxRefused("refused: sustainable pace")
    if minutes < MIN_TIMEBOX_MINUTES:
        raise ValueError(
            f"error: minutes must be from {MIN_TIMEBOX_MINUTES} to {MAX_TIMEBOX_MINUTES}"
        )
    started = datetime.now(timezone.utc).replace(microsecond=0)
    ended = started + timedelta(minutes=minutes)
    mode = "dry-run" if dry_run else "live"
    SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SESSION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"start {format_utc(started)} {minutes} {mode}\n")
    return format_utc(ended)


def switch_role() -> tuple[str, str]:
    """Flip the recorded role and append one switch line.

    The current role is the ``to`` field of the last ``switch`` line, or
    ``navigator`` when the log has no switch line yet.
    """
    current = "navigator"
    if SESSION_LOG.is_file():
        for line in SESSION_LOG.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 4 and parts[0] == "switch":
                current = parts[3]
    target = "driver" if current == "navigator" else "navigator"
    moment = datetime.now(timezone.utc).replace(microsecond=0)
    SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SESSION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"switch {format_utc(moment)} {current} {target}\n")
    return current, target


def session_status() -> tuple[int, int, bool]:
    """Return timebox count, switch count, and whether a live timebox is open.

    A missing log returns zeros and closed without creating ``.pair-timer/``.
    Open is true only when the last start line's mode is ``live``.
    """
    if not SESSION_LOG.is_file():
        return 0, 0, False
    timeboxes = 0
    switches = 0
    open_live = False
    for line in SESSION_LOG.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "start":
            timeboxes += 1
            open_live = len(parts) >= 4 and parts[3] == "live"
        elif parts[0] == "switch":
            switches += 1
    return timeboxes, switches, open_live
