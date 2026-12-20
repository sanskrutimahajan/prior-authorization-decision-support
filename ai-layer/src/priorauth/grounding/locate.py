"""Find a quote in ingested page text and return exact offsets.

Exact substring first; otherwise a whitespace-insensitive match (line breaks and spacing differ
between how the model copies text and how the page text stores it), mapped back to offsets in the
original page text. A quote that is not on the page is not grounded.
"""

from __future__ import annotations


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
