"""Document ingestion and quote grounding (PLAN.md Phase 3 Task 2): text layer first, OCR for
pages without one, a cache, and approximate quotes on OCR pages only (P-R1)."""

from __future__ import annotations

import random
import shutil
from functools import cache
from pathlib import Path

import pytest
from PIL import Image

from app.config import Settings
from app.grounding.approx import approximate_find, best_substring_distance, levenshtein
from app.grounding.locate import GroundedQuote, ground_quote, locate
from app.ingest.pdf import (
    IngestError,
    OcrResult,
    PageText,
    ingest_pdf,
    ingest_pdf_cached,
    normalize_layer_text,
)
from app.ingest.tesseract import TesseractOcr
from evals.charts import ChartCase
from evals.generators.charts import DEFAULT_SEED, generate, render

SETTINGS = Settings(ocr_dpi=150)


class FakeOcr:
    """Returns fixed text and counts calls, so tests run without Tesseract."""

    def __init__(self, text: str = "Scanned page text from OCR.", name: str = "fake 1.0") -> None:
        self.calls = 0
        self._text = text
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def recognize(self, image: Image.Image) -> OcrResult:
        self.calls += 1
        return OcrResult(text=self._text, confidence=90.0)


@cache
def _chart(case_id: str) -> ChartCase:
    return next(c for c in generate(DEFAULT_SEED) if c.id == case_id)


def _pdfs(tmp_path: Path, case_id: str) -> Path:
    render([_chart(case_id)], DEFAULT_SEED, tmp_path)
    return tmp_path / case_id


# --- edit distance --------------------------------------------------------------------------


def _dp(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]


def _dp_substring(p: str, t: str) -> int:
    return min(_dp(p, t[i:j]) for i in range(len(t) + 1) for j in range(i, len(t) + 1))


def test_edit_distances_match_dynamic_programming() -> None:
    rng = random.Random(3)
    for _ in range(200):
        a = "".join(rng.choice("abc ") for _ in range(rng.randint(0, 12)))
        b = "".join(rng.choice("abc ") for _ in range(rng.randint(0, 12)))
        assert levenshtein(a, b) == _dp(a, b)
        assert best_substring_distance(a[:6], b) == _dp_substring(a[:6], b)


def test_approximate_find_reports_ties_as_ambiguous() -> None:
    m = approximate_find("physical therapy", "x physical therapi y", 2)
    # the earliest end at the best distance: "physical therap"
    assert m is not None and (m.start, m.end, m.distance, m.ambiguous) == (2, 17, 1, False)
    tie = approximate_find("weeks", "6 weeks and 8 weeks", 0)
    assert tie is not None and tie.ambiguous
    assert approximate_find("physical therapy", "nothing alike here", 2) is None


# --- grounding ------------------------------------------------------------------------------


def test_locate_is_exact_then_whitespace_insensitive() -> None:
    page = "Completed 6 weeks\nof physical   therapy."
    assert locate("6 weeks", page) == (10, 17)
    start, end = locate("6 weeks of physical therapy.", page) or (0, 0)
    assert page[start:end] == "6 weeks\nof physical   therapy."
    assert locate("8 weeks", page) is None


QUOTE = "Completed 6 weeks of physical therapy without relief."
MISREAD = "Completed 6 weeks of physical therapv withont relief."  # 2 OCR errors


def _page(n: int, text: str, method: str) -> PageText:
    return PageText(page=n, text=text, method="ocr" if method == "ocr" else "text_layer")


def test_ocr_page_matches_approximately_and_keeps_the_page_text() -> None:
    pages = [_page(1, "Header only.", "text"), _page(2, "Note.\n" + MISREAD, "ocr")]
    g = ground_quote(QUOTE, pages, 0.10)
    assert isinstance(g, GroundedQuote)
    assert (g.page, g.approximate, g.text) == (2, True, MISREAD)
    assert pages[1].text[g.start : g.end] == MISREAD


def test_text_layer_pages_stay_strictly_verbatim() -> None:
    assert ground_quote(QUOTE, [_page(1, MISREAD, "text")], 0.10) == "not_found"


def test_rate_zero_turns_approximate_matching_off() -> None:
    assert ground_quote(QUOTE, [_page(1, MISREAD, "ocr")], 0.0) == "not_found"


def test_too_many_errors_or_a_tie_is_rejected() -> None:
    noisy = "Cornpleted 8 wceks of phvsical tberapv witbont rclief."
    assert ground_quote(QUOTE, [_page(1, noisy, "ocr")], 0.10) == "not_found"
    twice = MISREAD + "\n" + MISREAD.replace("withont", "withuut")
    assert ground_quote(QUOTE, [_page(1, twice, "ocr")], 0.10) == "approximate_quote_ambiguous"


def test_exact_beats_approximate_and_the_hinted_page_comes_first() -> None:
    pages = [_page(1, MISREAD, "ocr"), _page(2, QUOTE, "ocr"), _page(3, QUOTE, "text")]
    g = ground_quote(QUOTE, pages, 0.10)
    assert isinstance(g, GroundedQuote) and (g.page, g.approximate) == (2, False)
    hinted = ground_quote(QUOTE, pages, 0.10, page_hint=3)
    assert isinstance(hinted, GroundedQuote) and hinted.page == 3


# --- ingestion ------------------------------------------------------------------------------


def test_text_layer_is_used_and_scanned_pages_go_to_ocr(tmp_path: Path) -> None:
    folder = _pdfs(tmp_path, "chart-14")  # text documents, a scanned fax cover and referral
    for doc in _chart("chart-14").documents:
        ocr = FakeOcr()
        data = (folder / f"{doc.doc_id}.pdf").read_bytes()
        out = ingest_pdf(doc.doc_id, doc.doc_type, data, SETTINGS, ocr)
        assert [p.page for p in out.pages] == list(range(1, len(doc.page_texts) + 1))
        if doc.scanned:
            assert {p.method for p in out.pages} == {"ocr"}
            assert ocr.calls == len(out.pages) and out.ocr_engine == "fake 1.0"
        else:
            assert {p.method for p in out.pages} == {"text_layer"}
            assert ocr.calls == 0 and out.ocr_engine is None
            for page, gold in zip(out.pages, doc.page_texts, strict=True):
                # the PDF text layer keeps words and line breaks, not runs of spaces
                assert page.text.split() == gold.split()


def test_normalize_layer_text() -> None:
    assert normalize_layer_text("a  \r\nb\rc \r\n\r\n") == "a\nb\nc"


def test_a_corrupt_pdf_raises_ingest_error() -> None:
    with pytest.raises(IngestError):
        ingest_pdf("d", "progress_note", b"not a pdf", SETTINGS, FakeOcr())


def test_cache_skips_ocr_and_its_key_covers_bytes_settings_and_engine(tmp_path: Path) -> None:
    folder = _pdfs(tmp_path, "chart-14")
    data = (folder / "chart-14-referral.pdf").read_bytes()
    cache_dir = tmp_path / "cache"
    first = FakeOcr()
    a = ingest_pdf_cached("a", "referral", data, SETTINGS, first, cache_dir)
    again = FakeOcr()
    b = ingest_pdf_cached("b", "fax_referral", data, SETTINGS, again, cache_dir)
    assert first.calls == 1 and again.calls == 0
    assert (b.doc_id, b.doc_type, b.pages) == ("b", "fax_referral", a.pages)
    other_dpi = FakeOcr()
    ingest_pdf_cached("a", "referral", data, Settings(ocr_dpi=200), other_dpi, cache_dir)
    new_engine = FakeOcr(name="fake 2.0")
    ingest_pdf_cached("a", "referral", data, SETTINGS, new_engine, cache_dir)
    assert other_dpi.calls == new_engine.calls == 1
    assert len(list(cache_dir.glob("*.json"))) == 3


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract is not installed")
def test_tesseract_reads_a_scanned_note_and_every_quote_grounds(tmp_path: Path) -> None:
    case = _chart("chart-04")  # scanned progress note
    folder = _pdfs(tmp_path, case.id)
    settings = Settings()
    doc = next(d for d in case.documents if d.scanned)
    out = ingest_pdf(
        doc.doc_id, doc.doc_type, (folder / f"{doc.doc_id}.pdf").read_bytes(), settings,
        TesseractOcr(settings),
    )  # fmt: skip
    assert out.ocr_engine is not None and out.ocr_engine.startswith("tesseract")
    quotes = [q for f in case.expected.values() for q in f.quotes if q.doc_id == doc.doc_id]
    assert quotes
    for q in quotes:
        g = ground_quote(q.text, out.pages, settings.ocr_quote_max_error_rate, q.page)
        assert isinstance(g, GroundedQuote) and g.page == q.page, q.text
