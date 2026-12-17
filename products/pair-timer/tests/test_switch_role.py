"""Record a role switch from the command line."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

SWITCH_LINE = re.compile(
    r"^switch (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) (navigator|driver) (navigator|driver)$"
)


def parse_utc(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class SwitchRoleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_switch(self, cwd: Path | None = None):
        work = self.cwd if cwd is None else cwd
        env = os.environ.copy()
        env["PYTHONPATH"] = str(SRC)
        env.pop("PYTHONSTARTUP", None)
        return subprocess.run(
            [sys.executable, "-m", "pair_timer", "switch"],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
        )

    def test_switch_alternates_appends_and_keeps_earlier_start_lines(self):
        log_dir = self.cwd / ".pair-timer"
        log_dir.mkdir()
        log = log_dir / "session.log"
        start_line = "start 2026-01-01T00:00:00Z 25 live"
        log.write_text(start_line + "\n", encoding="utf-8")
        (self.cwd / "notes.txt").write_text("stay\n", encoding="utf-8")
        nested = self.cwd / "other"
        nested.mkdir()
        (nested / "file.txt").write_text("stay\n", encoding="utf-8")
        before = self._snapshot(self.cwd)

        first = self.run_switch()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stderr, "")
        self.assertEqual(first.stdout.strip(), "switch: navigator -> driver")

        second = self.run_switch()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(second.stderr, "")
        self.assertEqual(second.stdout.strip(), "switch: driver -> navigator")

        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], start_line)
        self.assertEqual(len(lines), 3)
        first_at = self.assert_switch_line(lines[1], "navigator", "driver")
        second_at = self.assert_switch_line(lines[2], "driver", "navigator")
        self.assertGreaterEqual(second_at, first_at)

        changed = self._changed(before, self._snapshot(self.cwd))
        self.assertEqual(changed, {".pair-timer/session.log"})

    def test_first_switch_on_an_empty_directory_only_creates_the_log(self):
        (self.cwd / "notes.txt").write_text("stay\n", encoding="utf-8")
        before = self._snapshot(self.cwd)

        result = self.run_switch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "switch: navigator -> driver")

        log = self.cwd / ".pair-timer" / "session.log"
        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assert_switch_line(lines[0], "navigator", "driver")
        self.assertEqual((self.cwd / "notes.txt").read_text(encoding="utf-8"), "stay\n")

        changed = self._changed(before, self._snapshot(self.cwd))
        self.assertEqual(changed, {".pair-timer/", ".pair-timer/session.log"})

    def assert_switch_line(self, line: str, source: str, target: str) -> datetime:
        match = SWITCH_LINE.fullmatch(line)
        self.assertIsNotNone(match, line)
        self.assertEqual(match.group(2), source)
        self.assertEqual(match.group(3), target)
        stamp = parse_utc(match.group(1))
        delta = (datetime.now(timezone.utc) - stamp).total_seconds()
        self.assertGreaterEqual(delta, -2, line)
        self.assertLess(delta, 30, line)
        return stamp

    def _snapshot(self, root: Path) -> dict[str, bytes | None]:
        found: dict[str, bytes | None] = {}
        for path in root.rglob("*"):
            rel = path.relative_to(root).as_posix()
            if path.is_dir():
                found[rel + "/"] = None
            elif path.is_file():
                found[rel] = path.read_bytes()
        return found

    def _changed(self, before: dict[str, bytes | None], after: dict[str, bytes | None]) -> set[str]:
        changed = set()
        for key in set(before) | set(after):
            if key not in before or key not in after or before[key] != after[key]:
                changed.add(key)
        return changed
