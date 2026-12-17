"""Phone layout and screen-reader basics for the landing page."""

from __future__ import annotations

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "src" / "landing" / "index.html"
TEMPLATE_NAME = "xp team template"
PHONE_WIDTH_PX = 375

_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_FIXED_PX = re.compile(
    r"(?<![\w-])(?:min-width|width)\s*:\s*(\d+(?:\.\d+)?)px\b",
    re.IGNORECASE,
)
_OVERFLOW_WRAP = re.compile(
    r"overflow-wrap\s*:\s*(?:break-word|anywhere)\b",
    re.IGNORECASE,
)
_NOWRAP = re.compile(r"white-space\s*:\s*nowrap\b", re.IGNORECASE)


def _names_template(text: str) -> bool:
    return TEMPLATE_NAME in " ".join(text.lower().split())


class AccessParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title = ""
        self.metas: list[dict[str, str]] = []
        self.headings: list[int] = []
        self.images: list[dict[str, str]] = []
        self.styles: list[str] = []
        self._title_parts: list[str] | None = None
        self._style_parts: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key.lower(): (value or "") for key, value in attrs}
        if tag == "html":
            self.lang = attr.get("lang", "")
        elif tag == "meta":
            self.metas.append(attr)
        elif tag == "title":
            self._title_parts = []
        elif tag == "img":
            self.images.append(attr)
        elif tag == "style":
            self._style_parts = []
        elif len(tag) == 2 and tag[0] == "h" and tag[1].isdigit():
            self.headings.append(int(tag[1]))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._title_parts is not None:
            self.title = "".join(self._title_parts).strip()
            self._title_parts = None
        elif tag == "style" and self._style_parts is not None:
            self.styles.append("".join(self._style_parts))
            self._style_parts = None

    def handle_data(self, data: str) -> None:
        if self._title_parts is not None:
            self._title_parts.append(data)
        if self._style_parts is not None:
            self._style_parts.append(data)


class LandingAccessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(PAGE.is_file(), f"missing landing page: {PAGE}")
        self.page = AccessParser()
        self.page.feed(PAGE.read_text(encoding="utf-8"))
        self.page.close()

    def test_lang_is_english(self) -> None:
        self.assertEqual(self.page.lang, "en")

    def test_viewport_meta(self) -> None:
        viewports = [
            meta.get("content", "")
            for meta in self.page.metas
            if meta.get("name", "").lower() == "viewport"
        ]
        self.assertEqual(len(viewports), 1, viewports)
        parts = {piece.strip().lower() for piece in re.split(r"[,;]", viewports[0])}
        self.assertIn("width=device-width", parts)
        scales = [part.split("=", 1)[1] for part in parts if part.startswith("initial-scale=")]
        self.assertEqual(scales, ["1"])

    def test_fits_375px_without_sideways_scroll(self) -> None:
        self.assertTrue(self.page.styles, "page needs CSS for a 375px layout")
        wraps = False
        for css in self.page.styles:
            visible = _CSS_COMMENT.sub("", css)
            for match in _FIXED_PX.finditer(visible):
                width = float(match.group(1))
                self.assertLessEqual(
                    width,
                    PHONE_WIDTH_PX,
                    f"{match.group(0)} is wider than a {PHONE_WIDTH_PX}px screen",
                )
            self.assertIsNone(
                _NOWRAP.search(visible),
                "white-space: nowrap can force sideways scrolling",
            )
            if _OVERFLOW_WRAP.search(visible):
                wraps = True
        self.assertTrue(wraps, "long words must wrap inside a 375px viewport")

    def test_heading_order(self) -> None:
        self.assertEqual(self.page.headings.count(1), 1, self.page.headings)
        self.assertTrue(self.page.headings, "page has no headings")
        self.assertEqual(self.page.headings[0], 1, self.page.headings)
        previous = 0
        for level in self.page.headings:
            self.assertLessEqual(
                level,
                previous + 1,
                f"heading level skipped: h{previous} then h{level}",
            )
            previous = level

    def test_images_have_alt_text(self) -> None:
        for image in self.page.images:
            self.assertIn("alt", image, image)
            self.assertTrue(image["alt"].strip(), image)

    def test_title_names_xp_team_template(self) -> None:
        self.assertTrue(self.page.title, "page has no title")
        self.assertTrue(_names_template(self.page.title), self.page.title)

    def test_description_names_xp_team_template(self) -> None:
        descriptions = [
            meta.get("content", "")
            for meta in self.page.metas
            if meta.get("name", "").lower() == "description"
        ]
        self.assertEqual(len(descriptions), 1, descriptions)
        self.assertTrue(_names_template(descriptions[0]), descriptions[0])


if __name__ == "__main__":
    unittest.main()
