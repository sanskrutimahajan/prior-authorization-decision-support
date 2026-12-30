"""Edit distance and approximate substring search (ported from ai-layer; its ADR 036).

Bit-parallel edit distance (Python integers as bit vectors), so a page-length search takes
milliseconds. Used by grounding on OCR-read pages and by the evaluation harness. Tests check the
distances against plain dynamic programming on random strings.
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_CANDIDATES = 50  # more equally good end positions than this: treat the quote as ambiguous


def normalize(text: str) -> str:
    """Collapse all whitespace to single spaces (line breaks and spacing differ between sources)."""
    return " ".join(text.split())


def _peq(pattern: str) -> dict[str, int]:
    peq: dict[str, int] = {}
    for i, ch in enumerate(pattern):
        peq[ch] = peq.get(ch, 0) | (1 << i)
    return peq


def levenshtein(a: str, b: str) -> int:
    """Edit distance (insertions, deletions, substitutions) between a and b."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    m = len(a)
    full = (1 << m) - 1
    top = 1 << (m - 1)
    peq = _peq(a)
    pv, mv, score = full, 0, m
    for ch in b:
        eq = peq.get(ch, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & full)
        mh = pv & xh
        if ph & top:
            score += 1
        elif mh & top:
            score -= 1
        ph = ((ph << 1) | 1) & full
        mh = (mh << 1) & full
        pv = mh | (~(xv | ph) & full)
        mv = ph & xv
    return score


def end_distances(pattern: str, text: str) -> list[int]:
    """For each position i of text: the smallest edit distance between pattern and a substring of
    text that ends at i (inclusive)."""
    m = len(pattern)
    full = (1 << m) - 1
    top = 1 << (m - 1)
    peq = _peq(pattern)
    pv, mv, score = full, 0, m
    out = []
    for ch in text:
        eq = peq.get(ch, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & full)
        mh = pv & xh
        if ph & top:
            score += 1
        elif mh & top:
            score -= 1
        ph = (ph << 1) & full  # no carry-in: a match may start anywhere in the text
        mh = (mh << 1) & full
        pv = mh | (~(xv | ph) & full)
        mv = ph & xv
        out.append(score)
    return out


def best_substring_distance(pattern: str, text: str) -> int:
    """Smallest edit distance between `pattern` and any substring of `text`."""
    if not pattern:
        return 0
    if not text:
        return len(pattern)
    return min(len(pattern), *end_distances(pattern, text))


@dataclass(frozen=True)
class ApproxMatch:
    start: int  # offsets in the searched text, end exclusive
    end: int
    distance: int
    ambiguous: bool  # another non-overlapping place is equally close


def _start_for(pattern: str, text: str, end: int, distance: int) -> int:
    """Start of the shortest substring ending at `end` (exclusive) within `distance` edits."""
    rev = end_distances(pattern[::-1], text[:end][::-1])
    for j, d in enumerate(rev):
        if d <= distance:
            return end - (j + 1)
    return max(0, end - len(pattern))  # unreachable for a distance from end_distances


def approximate_find(pattern: str, text: str, max_errors: int) -> ApproxMatch | None:
    """Best place of `pattern` in `text` within `max_errors` edits, or None."""
    if not pattern or not text:
        return None
    scores = end_distances(pattern, text)
    best = min(scores)
    if best > max_errors:
        return None
    ends = [i + 1 for i, d in enumerate(scores) if d == best]
    if len(ends) > MAX_CANDIDATES:
        start = _start_for(pattern, text, ends[0], best)
        return ApproxMatch(start, ends[0], best, ambiguous=True)
    spans: list[tuple[int, int]] = []
    for e in ends:
        s = _start_for(pattern, text, e, best)
        if spans and s < spans[-1][1]:  # overlaps the previous place: same location
            continue
        spans.append((s, e))
    start, end = spans[0]
    return ApproxMatch(start, end, best, ambiguous=len(spans) > 1)
