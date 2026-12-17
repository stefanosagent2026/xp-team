"""Dry-run a start so tests do not wait."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

STDOUT_LINE = re.compile(
    r"^Timebox started \((\d+)m\) ends (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)$"
)
DRY_LOG_LINE = re.compile(
    r"^start (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) (\d+) dry-run$"
)
USAGE = "usage: python -m pair_timer start [--minutes N] [--dry-run]\n"


def parse_utc(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class DryRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_start(self, *args: str, cwd: Path | None = None, guard_sleep: bool = False):
        work = self.cwd if cwd is None else cwd
        env = os.environ.copy()
        pythonpath = [str(SRC)]
        if guard_sleep:
            pythonpath.insert(0, str(work))
        env["PYTHONPATH"] = os.pathsep.join(pythonpath)
        env.pop("PYTHONSTARTUP", None)
        started = time.monotonic()
        result = subprocess.run(
            [sys.executable, "-m", "pair_timer", "start", *args],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=2,
        )
        elapsed = time.monotonic() - started
        return result, elapsed

    def test_dry_run_prints_timebox_logs_dry_run_and_finishes_quickly(self):
        (self.cwd / "sitecustomize.py").write_text(
            "\n".join(
                [
                    "import time",
                    "def _refuse(*args, **kwargs):",
                    "    raise RuntimeError('slept')",
                    "time.sleep = _refuse",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        result, elapsed = self.run_start("--dry-run", guard_sleep=True)
        self.assertLess(elapsed, 2, f"dry-run took {elapsed:.3f}s")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("slept", result.stderr)
        self.assertNotIn("slept", result.stdout)
        printed = STDOUT_LINE.fullmatch(result.stdout.strip())
        self.assertIsNotNone(
            printed,
            f"stdout missing timebox line with a UTC end time:\n{result.stdout}",
        )
        self.assertEqual(int(printed.group(1)), 25)
        log = (self.cwd / ".pair-timer" / "session.log").read_text(encoding="utf-8")
        logged = DRY_LOG_LINE.fullmatch(log.strip())
        self.assertIsNotNone(logged, log)
        self.assertEqual(int(logged.group(2)), 25)
        self.assertEqual(
            parse_utc(printed.group(2)),
            parse_utc(logged.group(1)) + timedelta(minutes=25),
        )

    def test_dry_run_then_minutes_51_refuses_without_a_start_line(self):
        self.assert_refused("--dry-run", "--minutes", "51")

    def test_minutes_51_then_dry_run_refuses_without_a_start_line(self):
        self.assert_refused("--minutes", "51", "--dry-run")

    def assert_refused(self, *args: str):
        result, elapsed = self.run_start(*args)
        self.assertLess(elapsed, 2, f"refused dry-run took {elapsed:.3f}s")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("refused: sustainable pace", result.stderr)
        self.assertNotIn("Timebox started", result.stdout)
        self.assertFalse((self.cwd / ".pair-timer").exists())

        kept = self.cwd / "kept"
        log_dir = kept / ".pair-timer"
        log_dir.mkdir(parents=True)
        log = log_dir / "session.log"
        log.write_text("keep me\n", encoding="utf-8")
        again, again_elapsed = self.run_start(*args, cwd=kept)
        self.assertLess(again_elapsed, 2)
        self.assertEqual(again.returncode, 2, again.stderr)
        self.assertIn("refused: sustainable pace", again.stderr)
        self.assertNotIn("Timebox started", again.stdout)
        self.assertEqual(log.read_text(encoding="utf-8"), "keep me\n")

    def test_unknown_or_duplicate_flags_exit_2_with_usage(self):
        for args in (
            ("--dry-run", "--dry-run"),
            ("--minutes", "25", "--minutes", "10"),
            ("--fast",),
            ("--minutes",),
        ):
            with self.subTest(args=args):
                work = self.cwd / "usage"
                work.mkdir(exist_ok=True)
                result, _elapsed = self.run_start(*args, cwd=work)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stderr, USAGE)
                self.assertNotIn("Timebox started", result.stdout)
                self.assertFalse((work / ".pair-timer").exists())
