"""Error rates and quote search for scoring OCR and evidence quotes.

The edit-distance functions live in the engine (`priorauth.grounding.approx`, ADR 036), so grounding
and scoring use one implementation; they are re-exported here for the harness.
"""

from __future__ import annotations

from priorauth.grounding.approx import best_substring_distance as best_substring_distance
from priorauth.grounding.approx import levenshtein as levenshtein
from priorauth.grounding.approx import normalize as normalize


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
