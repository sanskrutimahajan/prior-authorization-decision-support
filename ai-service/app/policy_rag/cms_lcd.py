"""Store the coverage text of a CMS Local Coverage Determination (LCD) as a policy snapshot.

Only the "Coverage Indications, Limitations, and/or Medical Necessity" section is kept: it is the
policy text the criteria come from. Billing and coding content (CPT code tables, whose
descriptions are AMA-licensed) is not part of that section and is never stored.

The page's HTML is turned into plain text that keeps the structure the chunker needs:
- a paragraph that is entirely bold (a sub-heading on the page) becomes `## heading`, except the
  bold connectors "AND" and "OR" between criteria;
- list items become `- item`, indented two spaces per nesting level; numbered lists get `1.`,
  `2.`, ... as the page shows them;
- reference markers (`<sup>5</sup>`) become `[5]`.
The stored text is the snapshot: its SHA-256 goes in `policies/manifest.json`, and criteria cite
it verbatim.

    uv run python -m app.policy_rag.cms_lcd --lcd-id 39240 --out ../policies/cms/L39240.txt
"""

from __future__ import annotations

import argparse
import hashlib
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path

import httpx2

LCD_URL = "https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid={lcd_id}"
SECTION_ID = "lblCoverageIndication"
_BLOCK = {"p", "div", "li", "ul", "ol", "br"}
_CONNECTORS = {"AND", "OR"}  # bold connectors between criteria stay plain text, not headings


class _CoverageText(HTMLParser):
    """Collects the text of the element with id `SECTION_ID`, keeping headings and lists."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._depth = 0  # element depth inside the section; 0 = outside
        self._lists: list[list[int | None]] = []  # one entry per open list: [counter] or [None]
        self._buf: list[tuple[str, bool]] = []  # (text, bold) pieces of the current block
        self._bold = 0
        self._sup = False
        self._prefix = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._depth == 0:
            if dict(attrs).get("id", "") == SECTION_ID:
                self._depth = 1
            return
        if tag not in {"br"}:
            self._depth += 1
        if tag in _BLOCK:
            self._flush()
        if tag in {"ul", "ol"}:
            self._lists.append([0 if tag == "ol" else None])
        elif tag == "li":
            self._prefix = self._item_prefix(attrs)
        elif tag in {"strong", "b"}:
            self._bold += 1
        elif tag == "sup":
            self._sup = True
            self._buf.append(("[", self._bold > 0))

    def handle_endtag(self, tag: str) -> None:
        if self._depth == 0:
            return
        self._depth -= 1
        if tag in _BLOCK:
            self._flush()
        if tag in {"ul", "ol"} and self._lists:
            self._lists.pop()
        elif tag in {"strong", "b"}:
            self._bold = max(0, self._bold - 1)
        elif tag == "sup":
            self._sup = False
            self._buf.append(("]", self._bold > 0))

    def handle_data(self, data: str) -> None:
        if self._depth > 0:
            self._buf.append((data, self._bold > 0))

    def _item_prefix(self, attrs: list[tuple[str, str | None]]) -> str:
        style = (dict(attrs).get("style") or "").replace(" ", "")
        if "list-style-type:none" in style:
            return ""  # a wrapper item the page does not show as a bullet
        level = sum(1 for lst in self._lists if lst) - 1
        indent = "  " * max(0, level)
        if not self._lists:
            return indent + "- "
        counter = self._lists[-1]
        if counter[0] is None:
            return indent + "- "
        counter[0] += 1
        return f"{indent}{counter[0]}. "

    def _flush(self) -> None:
        text = " ".join("".join(t for t, _ in self._buf).split())
        text = re.sub(r"\[\s*", "[", re.sub(r"\s*\]", "]", text))
        if text:
            visible = [t for t, _ in self._buf if t.strip() and t not in "[]"]
            all_bold = bool(visible) and all(b for t, b in self._buf if t.strip() and t not in "[]")
            if all_bold and not self._prefix and text.upper() not in _CONNECTORS:
                self.lines.append(f"## {text}")
            else:
                self.lines.append(self._prefix + text)
        self._buf = []
        self._prefix = ""


def coverage_text(html: str) -> str:
    """The coverage section of an LCD page as plain text (see the module docstring)."""
    parser = _CoverageText()
    parser.feed(html)
    parser.close()
    if not parser.lines:
        raise ValueError(f"no element with id {SECTION_ID!r} found")
    return "\n".join(parser.lines) + "\n"


def revision_effective_date(html: str) -> str | None:
    m = re.search(r'id="[^"]*lblRevisionEffectiveDate"[^>]*>([^<]*)<', html)
    return m.group(1).strip() if m else None


def fetch(lcd_id: int, timeout: float = 30.0) -> str:
    response = httpx2.get(LCD_URL.format(lcd_id=lcd_id), timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Store an LCD's coverage text as a snapshot.")
    parser.add_argument("--lcd-id", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    html = fetch(args.lcd_id)
    text = coverage_text(html)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"url {LCD_URL.format(lcd_id=args.lcd_id)}")
    print(f"retrieved {datetime.now(UTC).date().isoformat()}")
    print(f"revision effective {revision_effective_date(html)}")
    print(f"sha256 {hashlib.sha256(text.encode('utf-8')).hexdigest()}")
    print(f"wrote {args.out} ({len(text)} characters)")


if __name__ == "__main__":
    main()
