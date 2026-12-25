"""Approximate quote search and OCR-only approximate grounding (ADR 036)."""

from __future__ import annotations

import random

import pytest

from priorauth.extraction.extract import ground
from priorauth.grounding.approx import approximate_find, end_distances, levenshtein
from priorauth.grounding.locate import locate_approx
from priorauth.ingest.pdf import IngestedDocument, PageText


def _dp_end(pattern: str, text: str) -> list[int]:
    prev = list(range(len(pattern) + 1))
    out = []
    for ch in text:
        cur = [0]
        for i, pc in enumerate(pattern, 1):
            cur.append(min(prev[i] + 1, cur[i - 1] + 1, prev[i - 1] + (pc != ch)))
        out.append(cur[-1])
        prev = cur
    return out


def test_end_distances_match_dynamic_programming() -> None:
    rng = random.Random(3)
    for _ in range(300):
        p = "".join(rng.choice("abc ") for _ in range(rng.randint(1, 12)))
        t = "".join(rng.choice("abc ") for _ in range(rng.randint(1, 40)))
        assert end_distances(p, t) == _dp_end(p, t)


def test_approximate_find_spans_and_ambiguity() -> None:
    text = "Total sleep time 6.2 hours. AHI 18.4 events/hour."
    m = approximate_find("AHl 18.4 events/hour", text, 2)  # OCR-style l for I
    assert m and text[m.start : m.end] == "AHI 18.4 events/hour" and m.distance == 1
    assert not m.ambiguous
    assert levenshtein(text[m.start : m.end], "AHl 18.4 events/hour") == 1
    assert approximate_find("completely different", text, 2) is None
    twice = "AHI 18.4 then AHI 18.4"
    assert approximate_find("AHI 18.4", twice, 1).ambiguous  # type: ignore[union-attr]
    assert approximate_find("", text, 1) is None


def test_locate_approx_maps_back_through_whitespace() -> None:
    page = "Header\nRecording  time:\n  7.1 hours\nOther"
    found = locate_approx("Recording time: 7.l hours", page, 0.1)
    assert found is not None
    start, end, ambiguous = found
    assert page[start:end] == "Recording  time:\n  7.1 hours" and not ambiguous
    assert locate_approx("short", page, 0.1) is None  # 5 chars: 0 edits allowed, not on page
    assert locate_approx("   ", page, 0.1) is None


def _doc(*pages: tuple[str, str]) -> IngestedDocument:
    return IngestedDocument(
        doc_id="d",
        doc_type="note",
        source_sha256="x",
        pages=[
            PageText(page=i, text=t, method=m)  # type: ignore[arg-type]
            for i, (t, m) in enumerate(pages, 1)
        ],
    )


@pytest.mark.parametrize(
    ("method", "rate", "flags"),
    [
        ("ocr", 0.1, ["approximate_quote"]),
        ("ocr", 0.0, ["ungrounded"]),  # switched off
        ("text_layer", 0.1, ["ungrounded"]),  # text layer: exact only
    ],
)
def test_ground_is_approximate_only_on_ocr_pages(
    method: str, rate: float, flags: list[str]
) -> None:
    doc = _doc(("Study date: 05/O8/2026\nAHI 18.4", method))
    ev, got = ground("Study date: 05/08/2026", 1, doc, rate)
    assert got == flags
    if ev is not None:
        assert ev.quote == "Study date: 05/O8/2026"  # the page's own text, not the model's copy


def test_ground_prefers_exact_anywhere_then_flags_page_and_ambiguity() -> None:
    doc = _doc(("Visit 05/O8/2026 noted", "ocr"), ("Visit 05/08/2026 noted", "text_layer"))
    ev, flags = ground("Visit 05/08/2026 noted", 1, doc, 0.1)
    assert ev and ev.page == 2 and flags == ["page_corrected"]  # exact on page 2 beats approx on 1
    doc = _doc(("intro", "text_layer"), ("Score: 42 points total", "ocr"))
    ev, flags = ground("Score: 4Z points total", 1, doc, 0.1)
    assert ev and ev.page == 2 and flags == ["approximate_quote", "page_corrected"]
    doc = _doc(("Score: 42 points total; Score: 43 points total", "ocr"))
    assert ground("Score: 4Z points total", 1, doc, 0.1) == (None, ["approximate_quote_ambiguous"])
