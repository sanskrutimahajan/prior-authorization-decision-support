"""Edit distance and approximate quote search for scoring OCR and evidence quotes.

Both use a bit-parallel edit-distance algorithm with Python integers as bit vectors, so a
page-length comparison takes milliseconds instead of seconds. Tests check both against plain
dynamic programming on random strings.
"""

from __future__ import annotations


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


def best_substring_distance(pattern: str, text: str) -> int:
    """Smallest edit distance between `pattern` and any substring of `text`."""
    if not pattern:
        return 0
    m = len(pattern)
    if not text:
        return m
    full = (1 << m) - 1
    top = 1 << (m - 1)
    peq = _peq(pattern)
    pv, mv, score = full, 0, m
    best = m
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
        best = min(best, score)
    return best


def cer(hypothesis: str, reference: str) -> float:
    """Character error rate after whitespace normalization."""
    ref = normalize(reference)
    return levenshtein(ref, normalize(hypothesis)) / max(len(ref), 1)


def alnum_cer(hypothesis: str, reference: str) -> float:
    """CER over letters and digits only: ignores stray punctuation from scan specks, still counts
    misread characters and text read out of order."""
    ref = "".join(ch for ch in reference if ch.isalnum())
    hyp = "".join(ch for ch in hypothesis if ch.isalnum())
    return levenshtein(ref, hyp) / max(len(ref), 1)


def wer(hypothesis: str, reference: str) -> float:
    """Word error rate: edit distance over words, using one character per distinct word."""
    ref_words, hyp_words = normalize(reference).split(" "), normalize(hypothesis).split(" ")
    vocab: dict[str, str] = {}
    for w in [*ref_words, *hyp_words]:
        vocab.setdefault(w, chr(0xE000 + len(vocab)))
    ref = "".join(vocab[w] for w in ref_words)
    hyp = "".join(vocab[w] for w in hyp_words)
    return levenshtein(ref, hyp) / max(len(ref), 1)


def quote_found(quote: str, text: str, max_error_rate: float = 0.0) -> bool:
    """Is the quote in the text, exactly (default) or within an error rate, after normalization?"""
    q, t = normalize(quote), normalize(text)
    if max_error_rate == 0.0:
        return q in t
    return best_substring_distance(q, t) <= int(max_error_rate * len(q))
