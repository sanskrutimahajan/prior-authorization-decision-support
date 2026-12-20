"""Edit distance, approximate quote search and error rates."""

from __future__ import annotations

import random

from priorauth_evals.textmatch import (
    alnum_cer,
    best_substring_distance,
    cer,
    levenshtein,
    normalize,
    quote_found,
    wer,
)


def _dp(a: str, b: str, free_start: bool = False) -> int:
    prev = [0] * (len(b) + 1) if free_start else list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return min(prev) if free_start else prev[-1]


def test_bit_parallel_matches_dynamic_programming() -> None:
    rng = random.Random(0)
    for _ in range(1500):
        a = "".join(rng.choice("ab c") for _ in range(rng.randint(0, 25)))
        b = "".join(rng.choice("ab c") for _ in range(rng.randint(0, 25)))
        assert levenshtein(a, b) == _dp(a, b)
        assert best_substring_distance(a, b) == _dp(a, b, free_start=True)


def test_long_strings_beyond_64_bits() -> None:
    a = "apnea-hypopnea index " * 10
    assert levenshtein(a, a.replace("index", "indox")) == 10
    assert best_substring_distance("AHI 23.4", "Total AHl 23.4 events") == 1


def test_error_rates() -> None:
    assert normalize(" a \n b  c ") == "a b c"
    assert cer("AHI  23.4", "AHI\n23.4") == 0.0
    assert cer("AHl 23.4", "AHI 23.4") == 1 / 8
    assert alnum_cer("AHI, 23.4 ;", "AHI 23.4") == 0.0  # stray punctuation ignored
    assert wer("the AHI was 23.4", "the AHI is 23.4") == 0.25
    assert cer("", "") == 0.0 and wer("x", "") == 1.0


def test_quote_found_exact_and_fuzzy() -> None:
    page = "Impression:\nObstructive sleep apnea (G47. 33), moderate."
    assert not quote_found("Obstructive sleep apnea (G47.33)", page)
    assert quote_found("Obstructive sleep apnea (G47.33)", page, max_error_rate=0.1)
    assert quote_found("Obstructive sleep\napnea", page)
    assert not quote_found("central sleep apnea", page, max_error_rate=0.1)
