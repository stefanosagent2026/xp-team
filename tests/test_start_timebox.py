"""Start a 25-minute timebox from the command line."""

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

UTC_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
LOG_LINE = re.compile(r"^start (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) 25 live$")


def parse_utc(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class StartTimeboxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_start(self):
        env = os.environ.copy()
        # The working directory is on the path so a test can install sitecustomize.
        env["PYTHONPATH"] = os.pathsep.join([str(self.cwd), str(SRC)])
        env.pop("PYTHONSTARTUP", None)
        return subprocess.run(
            [sys.executable, "-m", "pair_timer", "start"],
            cwd=self.cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
        )

    def test_start_prints_timebox_and_exits_zero(self):
        result = self.run_start()
        self.assertEqual(result.returncode, 0, result.stderr)
        printed = None
        for line in result.stdout.splitlines():
            if "Timebox started (25m)" in line and UTC_ISO.search(line):
                printed = line
                break
        self.assertIsNotNone(
            printed,
            f"stdout missing timebox line with a UTC end time:\n{result.stdout}",
        )
        stamps = UTC_ISO.findall(printed)
        self.assertEqual(len(stamps), 1, printed)
        log = (self.cwd / ".pair-timer" / "session.log").read_text(encoding="utf-8")
        logged = LOG_LINE.match(log.strip())
        self.assertIsNotNone(logged, log)
        self.assertEqual(parse_utc(stamps[0]), parse_utc(logged.group(1)) + timedelta(minutes=25))

    def test_start_appends_one_live_log_line(self):
        log_dir = self.cwd / ".pair-timer"
        log_dir.mkdir()
        log = log_dir / "session.log"
        log.write_text("keep me\n", encoding="utf-8")

        result = self.run_start()
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "keep me")
        self.assertEqual(len(lines), 2)
        self.assertRegex(lines[1], LOG_LINE)

    def test_start_does_not_open_a_network_connection(self):
        (self.cwd / "sitecustomize.py").write_text(
            "\n".join(
                [
                    "import socket",
                    "def _refuse(self, *args, **kwargs):",
                    "    raise RuntimeError('network connection opened')",
                    "socket.socket.connect = _refuse",
                    "socket.socket.connect_ex = _refuse",
                    "def _refuse_call(*args, **kwargs):",
                    "    raise RuntimeError('network connection opened')",
                    "socket.create_connection = _refuse_call",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        result = self.run_start()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("network connection opened", result.stderr)
        self.assertNotIn("network connection opened", result.stdout)
