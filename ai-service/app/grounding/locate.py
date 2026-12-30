"""Find a quote in ingested page text and return exact offsets.

Exact substring first; otherwise a whitespace-insensitive match (line breaks and spacing differ
between how the model copies text and how the page text stores it), mapped back to offsets in the
original page text. A quote that is not on the page is not grounded.

`locate_approx` (OCR-read pages only: PLAN.md P-R1, ai-layer ADR 036) allows edits up to a share of
the quote's length on the whitespace-collapsed text, and reports whether the best place is unique.

Ported from ai-layer `priorauth/grounding/locate.py`; `ground_quote` (across pages) is new.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.grounding.approx import approximate_find
from app.ingest.pdf import PageText


def _collapse(text: str) -> tuple[str, list[int]]:
    """Text with runs of whitespace turned into one space, plus each char's original index."""
    out: list[str] = []
    index: list[int] = []
    prev_space = True
    for i, ch in enumerate(text):
        if ch.isspace():
            if not prev_space:
                out.append(" ")
                index.append(i)
            prev_space = True
        else:
            out.append(ch)
            index.append(i)
            prev_space = False
    return "".join(out), index


def locate(quote: str, page_text: str) -> tuple[int, int] | None:
    """(start, end) of the quote in page_text, or None."""
    q = quote.strip()
    if not q:
        return None
    i = page_text.find(q)
    if i >= 0:
        return i, i + len(q)
    collapsed, index = _collapse(page_text)
    cq, _ = _collapse(q)
    cq = cq.strip()
    j = collapsed.find(cq)
    if j < 0:
        return None
    return index[j], index[j + len(cq) - 1] + 1


def locate_approx(
    quote: str, page_text: str, max_error_rate: float
) -> tuple[int, int, bool] | None:
    """(start, end, ambiguous) of the closest place within floor(rate x quote length) edits, on
    whitespace-collapsed text, mapped back to offsets in page_text; None if there is none."""
    cq = _collapse(quote)[0].strip()
    if not cq:
        return None
    collapsed, index = _collapse(page_text)
    m = approximate_find(cq, collapsed, int(max_error_rate * len(cq)))
    if m is None:
        return None
    start, end = m.start, m.end
    while start < end and collapsed[start] == " ":
        start += 1
    while end > start and collapsed[end - 1] == " ":
        end -= 1
    if start >= end:
        return None
    return index[start], index[end - 1] + 1, m.ambiguous


@dataclass(frozen=True)
class GroundedQuote:
    """Where a quote is: page (from 1), offsets in that page's text, and the page's own text there
    (never the model's copy). `approximate` is True when it was matched by edit distance."""

    page: int
    start: int
    end: int
    text: str
    approximate: bool


GroundingFailure = Literal["not_found", "approximate_quote_ambiguous"]


def ground_quote(
    quote: str,
    pages: Sequence[PageText],
    max_error_rate: float,
    page_hint: int | None = None,
) -> GroundedQuote | GroundingFailure:
    """Find a quote in a document's pages.

    Exact (or whitespace-insensitive) on every page first, the hinted page before the others.
    Only if that fails, an approximate match on OCR-read pages, within floor(rate x quote length)
    edits; a tie between two places on a page is rejected as ambiguous. Text-layer pages are never
    matched approximately, and a rate of 0 turns approximate matching off.
    """
    ordered = sorted(pages, key=lambda p: p.page != page_hint)
    for p in ordered:
        found = locate(quote, p.text)
        if found:
            return GroundedQuote(p.page, *found, p.text[found[0] : found[1]], approximate=False)
    if max_error_rate <= 0:
        return "not_found"
    ambiguous = False
    for p in ordered:
        if p.method != "ocr":
            continue
        approx = locate_approx(quote, p.text, max_error_rate)
        if approx is None:
            continue
        start, end, tie = approx
        if tie:
            ambiguous = True
            continue
        return GroundedQuote(p.page, start, end, p.text[start:end], approximate=True)
    return "approximate_quote_ambiguous" if ambiguous else "not_found"
