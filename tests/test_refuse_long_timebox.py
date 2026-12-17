"""Refuse a timebox over 50 minutes."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

STDOUT_LINE = re.compile(
    r"^Timebox started \((\d+)m\) ends (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)$"
)
LOG_LINE = re.compile(
    r"^start (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) (\d+) live$"
)


def parse_utc(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class RefuseLongTimeboxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_start(self, *args: str, cwd: Path | None = None):
        work = self.cwd if cwd is None else cwd
        env = os.environ.copy()
        env["PYTHONPATH"] = str(SRC)
        env.pop("PYTHONSTARTUP", None)
        return subprocess.run(
            [sys.executable, "-m", "pair_timer", "start", *args],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
        )

    def assert_started(self, minutes: int, *args: str):
        result = self.run_start(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        printed = STDOUT_LINE.fullmatch(result.stdout.strip())
        self.assertIsNotNone(
            printed,
            f"stdout missing timebox line:\n{result.stdout}",
        )
        self.assertEqual(int(printed.group(1)), minutes)
        log_path = self.cwd / ".pair-timer" / "session.log"
        logged = LOG_LINE.fullmatch(log_path.read_text(encoding="utf-8").strip())
        self.assertIsNotNone(logged, log_path.read_text(encoding="utf-8"))
        self.assertEqual(int(logged.group(2)), minutes)
        self.assertEqual(
            parse_utc(printed.group(2)),
            parse_utc(logged.group(1)) + timedelta(minutes=minutes),
        )

    def test_default_minutes_stays_25(self):
        self.assert_started(25)

    def test_minutes_1_is_the_shortest_timebox(self):
        self.assert_started(1, "--minutes", "1")

    def test_minutes_25_and_50_start(self):
        for minutes in (25, 50):
            with self.subTest(minutes=minutes):
                work = self.cwd / str(minutes)
                work.mkdir()
                result = self.run_start("--minutes", str(minutes), cwd=work)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                printed = STDOUT_LINE.fullmatch(result.stdout.strip())
                self.assertIsNotNone(printed, result.stdout)
                self.assertEqual(int(printed.group(1)), minutes)
                log_path = work / ".pair-timer" / "session.log"
                logged = LOG_LINE.fullmatch(log_path.read_text(encoding="utf-8").strip())
                self.assertIsNotNone(logged, log_path.read_text(encoding="utf-8"))
                self.assertEqual(int(logged.group(2)), minutes)
                self.assertEqual(
                    parse_utc(printed.group(2)),
                    parse_utc(logged.group(1)) + timedelta(minutes=minutes),
                )

    def test_minutes_51_refuses_without_touching_the_log(self):
        result = self.run_start("--minutes", "51")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("refused: sustainable pace", result.stderr)
        self.assertNotIn("Timebox started", result.stdout)
        self.assertFalse((self.cwd / ".pair-timer").exists())

        kept = self.cwd / "kept"
        log_dir = kept / ".pair-timer"
        log_dir.mkdir(parents=True)
        log = log_dir / "session.log"
        log.write_text("keep me\n", encoding="utf-8")
        again = self.run_start("--minutes", "51", cwd=kept)
        self.assertEqual(again.returncode, 2, again.stderr)
        self.assertIn("refused: sustainable pace", again.stderr)
        self.assertEqual(log.read_text(encoding="utf-8"), "keep me\n")

    def test_invalid_minutes_exit_2_without_touching_the_log(self):
        for raw in ("abc", "0", "-5"):
            with self.subTest(raw=raw):
                work = self.cwd / f"fresh-{raw}"
                work.mkdir()
                result = self.run_start("--minutes", raw, cwd=work)
                self.assertEqual(result.returncode, 2)
                self.assertNotEqual(result.stderr.strip(), "")
                self.assertNotIn("Timebox started", result.stdout)
                self.assertFalse((work / ".pair-timer").exists())

                kept = self.cwd / f"kept-{raw}"
                log_dir = kept / ".pair-timer"
                log_dir.mkdir(parents=True)
                log = log_dir / "session.log"
                log.write_text("keep me\n", encoding="utf-8")
                again = self.run_start("--minutes", raw, cwd=kept)
                self.assertEqual(again.returncode, 2)
                self.assertNotEqual(again.stderr.strip(), "")
                self.assertEqual(log.read_text(encoding="utf-8"), "keep me\n")
