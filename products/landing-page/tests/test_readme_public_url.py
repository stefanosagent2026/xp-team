"""The repository README names the public landing-page URL."""

from __future__ import annotations

import unittest
from pathlib import Path

README = Path(__file__).resolve().parents[3] / "README.md"
PUBLIC_URL = "https://stefanosagent2026.github.io/xp-team/"


class ReadmePublicUrlTests(unittest.TestCase):
    def test_readme_lists_the_github_pages_url(self) -> None:
        self.assertTrue(README.is_file(), f"missing README: {README}")
        text = README.read_text(encoding="utf-8")
        self.assertIn(PUBLIC_URL, text)


if __name__ == "__main__":
    unittest.main()
