"""Landing page that pitches the XP team template."""

from __future__ import annotations

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "src" / "landing" / "index.html"

ROLES = ("Customer", "Coach", "Tracker", "Driver", "Navigator", "Tester")
TEMPLATE_URL = "https://github.com/stefanosagent2026/xp-team"
TEMPLATE_LABEL = "Use the template"
PUBLIC_URL = "https://stefanosagent2026.github.io/xp-team/"

_IMPORT = re.compile(r"@import\b", re.IGNORECASE)
_URL = re.compile(r"url\(\s*([\"']?)([^)\"']+)\1\s*\)", re.IGNORECASE)
_ROLE_LINE = re.compile(
    r"^(Customer|Coach|Tracker|Driver|Navigator|Tester)\b\s+(\S(?:.*\S)?)$"
)


def _external_style_refs(css: str) -> list[str]:
    found = []
    if _IMPORT.search(css):
        found.append("@import")
    for _quote, target in _URL.findall(css):
        value = target.strip()
        if value.lower().startswith(("http://", "https://", "//")):
            found.append(value)
    return found


class LandingParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.has_main = False
        self.h1: list[str] = []
        self.paragraphs: list[str] = []
        self.items: list[str] = []
        self.anchors: list[tuple[str, str]] = []
        self.script_tags = 0
        self.external_resources: list[tuple[str, str]] = []
        self.canonical: list[str] = []
        self.styles: list[str] = []
        self._open: list[dict] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key.lower(): (value or "") for key, value in attrs}
        if tag == "html":
            self.lang = attr.get("lang", "")
        if tag == "main":
            self.has_main = True
        if tag == "script":
            self.script_tags += 1
        if tag == "link" and attr.get("rel", "").lower() == "canonical":
            self.canonical.append(attr.get("href", ""))
        if tag in {"link", "img", "iframe"}:
            rel = attr.get("rel", "").lower()
            for key in ("href", "src"):
                value = attr.get(key, "")
                if not value.lower().startswith(("http://", "https://")):
                    continue
                # The canonical link names this page. It is not a script, font, or tracker.
                if tag == "link" and rel == "canonical":
                    continue
                self.external_resources.append((tag, value))
        buf = [] if tag in {"h1", "p", "li", "a", "style"} else None
        if tag not in {"meta", "link", "img", "br", "hr", "input", "source", "wbr"}:
            self._open.append({"tag": tag, "buf": buf, "href": attr.get("href", "")})

    def handle_endtag(self, tag: str) -> None:
        while self._open:
            node = self._open.pop()
            if node["tag"] != tag:
                continue
            text = "".join(node["buf"] or [])
            if tag == "h1":
                self.h1.append(text.strip())
            elif tag == "p":
                self.paragraphs.append(text.strip())
            elif tag == "li":
                self.items.append(text)
            elif tag == "a":
                self.anchors.append((node["href"], " ".join(text.split())))
            elif tag == "style":
                self.styles.append(text)
            break

    def handle_data(self, data: str) -> None:
        for node in self._open:
            if node["buf"] is not None:
                node["buf"].append(data)


class LandingPageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(PAGE.is_file(), f"missing landing page: {PAGE}")
        self.raw = PAGE.read_text(encoding="utf-8")
        self.page = LandingParser()
        self.page.feed(self.raw)
        self.page.close()

    def test_heading_and_intro(self) -> None:
        self.assertEqual(self.page.h1, ["XP Team Template"])
        self.assertEqual(len(self.page.paragraphs), 1, self.page.paragraphs)
        intro = " ".join(self.page.paragraphs[0].split())
        self.assertIn("runs an XP team of six Grok Bots", intro)
        self.assertIn("GitHub as the system of record", intro)
        self.assertLess(len(intro), 240, intro)
        self.assertNotIn("\n", self.page.paragraphs[0].strip())

    def test_six_roles_each_have_a_one_line_description(self) -> None:
        found: dict[str, str] = {}
        visible_items = []
        for raw in self.page.items:
            lines = [line.strip() for line in raw.splitlines() if line.strip()]
            self.assertEqual(len(lines), 1, raw)
            visible = " ".join(raw.split())
            visible_items.append(visible)
            match = _ROLE_LINE.match(visible)
            self.assertIsNotNone(match, visible)
            assert match is not None
            role, description = match.group(1), match.group(2)
            self.assertNotIn(role, found)
            self.assertNotIn("\n", description)
            found[role] = description
        self.assertEqual(tuple(found), ROLES)
        self.assertEqual(len(visible_items), len(ROLES))

    def test_use_the_template_link(self) -> None:
        labeled = [href for href, text in self.page.anchors if text == TEMPLATE_LABEL]
        self.assertEqual(labeled, [TEMPLATE_URL])

    def test_canonical_public_url(self) -> None:
        self.assertEqual(self.page.canonical, [PUBLIC_URL])

    def test_no_external_script_font_or_tracker(self) -> None:
        self.assertEqual(self.page.script_tags, 0)
        self.assertEqual(self.page.external_resources, [])
        for css in self.page.styles:
            self.assertEqual(_external_style_refs(css), [])

    def test_semantic_document(self) -> None:
        self.assertTrue(self.raw.lstrip().lower().startswith("<!doctype html>"))
        self.assertEqual(self.page.lang, "en")
        self.assertTrue(self.page.has_main)


if __name__ == "__main__":
    unittest.main()
