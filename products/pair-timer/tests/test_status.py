"""Print session counts without changing the log."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args: str):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(SRC)
        env.pop("PYTHONSTARTUP", None)
        return subprocess.run(
            [sys.executable, "-m", "pair_timer", *args],
            cwd=self.cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=2,
        )

    def assert_status(self, timeboxes: int, switches: int, open_session: bool):
        log = self.cwd / ".pair-timer" / "session.log"
        before = log.read_bytes() if log.is_file() else None
        before_mtime = log.stat().st_mtime_ns if before is not None else None
        directory = self.cwd / ".pair-timer"
        directory_existed = directory.exists()
        result = self.run_cli("status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        state = "yes" if open_session else "no"
        self.assertEqual(
            result.stdout,
            f"timeboxes: {timeboxes}\nswitches: {switches}\nopen: {state}\n",
        )
        if before is None:
            self.assertFalse(log.exists())
            if not directory_existed:
                self.assertFalse(directory.exists())
        else:
            self.assertEqual(log.read_bytes(), before)
            self.assertEqual(log.stat().st_mtime_ns, before_mtime)
        return result

    def test_missing_log_prints_zeros_and_exits_zero(self):
        self.assert_status(0, 0, False)

    def test_missing_log_file_does_not_create_one(self):
        (self.cwd / ".pair-timer").mkdir()
        self.assert_status(0, 0, False)

    def test_live_start_is_open_with_one_timebox(self):
        started = self.run_cli("start")
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assert_status(1, 0, True)

    def test_dry_run_counts_as_a_closed_timebox(self):
        started = self.run_cli("start", "--dry-run")
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assert_status(1, 0, False)

    def test_dry_run_after_live_counts_both_and_stays_closed(self):
        live = self.run_cli("start")
        self.assertEqual(live.returncode, 0, live.stderr)
        dry = self.run_cli("start", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assert_status(2, 0, False)

    def test_live_after_dry_run_is_open(self):
        dry = self.run_cli("start", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        live = self.run_cli("start")
        self.assertEqual(live.returncode, 0, live.stderr)
        self.assert_status(2, 0, True)

    def test_switch_lines_are_counted(self):
        started = self.run_cli("start")
        self.assertEqual(started.returncode, 0, started.stderr)
        first = self.run_cli("switch")
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_cli("switch")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assert_status(1, 2, True)

    def test_status_does_not_modify_the_log(self):
        log_dir = self.cwd / ".pair-timer"
        log_dir.mkdir()
        log = log_dir / "session.log"
        log.write_bytes(
            b"keep me\n"
            b"start 2026-12-17T14:00:00Z 25 live\n"
            b"switch 2026-12-17T14:05:00Z navigator driver\n"
            b"start 2026-12-17T14:10:00Z 25 dry-run\n"
        )
        self.assert_status(2, 1, False)
