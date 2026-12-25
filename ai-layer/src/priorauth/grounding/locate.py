"""Find a quote in ingested page text and return exact offsets.

Exact substring first; otherwise a whitespace-insensitive match (line breaks and spacing differ
between how the model copies text and how the page text stores it), mapped back to offsets in the
original page text. A quote that is not on the page is not grounded.

`locate_approx` (ADR 036, OCR-read pages only) allows edits up to a share of the quote's length on
the whitespace-collapsed text, and reports whether the best place is unique.
"""

from __future__ import annotations

from priorauth.grounding.approx import approximate_find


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
