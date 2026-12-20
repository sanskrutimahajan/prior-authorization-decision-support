"""Ingestion: text layer when present, OCR otherwise; page numbers and provenance kept."""

from __future__ import annotations

import hashlib
import io
import random
import shutil
from pathlib import Path

import pytest
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from priorauth.config import IngestSettings, load_settings
from priorauth.ingest.pdf import (
    OcrResult,
    has_text_layer,
    ingest_pdf,
    normalize_layer_text,
)
from priorauth.ingest.tesseract import TesseractOcr, _mean_word_confidence
from priorauth_datagen.paged import GEOMETRIES, Ev, PagedDoc, layout, render_scanned_pdf
from priorauth_datagen.paged import render_text_pdf as render_text
from priorauth_evals.ingested import ingest_case
from priorauth_evals.textmatch import cer

SETTINGS: IngestSettings = load_settings().ingest


class FakeOcr:
    name = "fake-ocr 1.0"

    def __init__(self, text: str = "OCR TEXT") -> None:
        self.calls = 0
        self.text = text

    def recognize(self, image: Image.Image) -> OcrResult:
        self.calls += 1
        assert image.width > 1000  # rendered at OCR resolution
        return OcrResult(text=f"{self.text} {self.calls}", confidence=88.5)


def _laid(n_filler: int = 3):  # type: ignore[no-untyped-def]
    d = PagedDoc("note_001", "office_note")
    d.set_header(("Clinic",), ("DOB: ", Ev("1/2/60")))
    d.add("VISIT NOTE", style="title")
    for i in range(n_filler):
        d.add(f"Line {i}: the patient was seen today and the plan was reviewed in detail.")
    return layout(d, GEOMETRIES["large"])


def _pdf_bytes(tmp_path: Path, scanned: bool, n_filler: int = 3) -> tuple[bytes, list[str]]:
    laid = _laid(n_filler)
    path = tmp_path / ("s.pdf" if scanned else "t.pdf")
    if scanned:
        render_scanned_pdf(laid, path, random.Random(0))
    else:
        render_text(laid, path)
    return path.read_bytes(), laid.page_texts


def test_layer_text_normalization() -> None:
    assert normalize_layer_text("A  \r\nB\r\n\r\nC  \r\n") == "A\nB\n\nC"
    assert has_text_layer("ab cd", 4) and not has_text_layer(" a \n b ", 3)


def test_text_layer_pages_skip_ocr(tmp_path: Path) -> None:
    data, gold = _pdf_bytes(tmp_path, scanned=False, n_filler=60)
    ocr = FakeOcr()
    doc = ingest_pdf("note_001", "office_note", data, SETTINGS, ocr)
    assert ocr.calls == 0 and doc.ocr_engine is None
    assert [p.page for p in doc.pages] == list(range(1, len(gold) + 1)) and len(gold) > 1
    assert all(p.method == "text_layer" and p.ocr_confidence is None for p in doc.pages)
    assert [" ".join(p.text.split()) for p in doc.pages] == [" ".join(g.split()) for g in gold]
    assert doc.source_sha256 == hashlib.sha256(data).hexdigest()


def test_image_only_pages_go_to_ocr(tmp_path: Path) -> None:
    data, gold = _pdf_bytes(tmp_path, scanned=True, n_filler=60)
    ocr = FakeOcr()
    doc = ingest_pdf("note_001", "office_note", data, SETTINGS, ocr)
    assert ocr.calls == len(gold) == len(doc.pages)
    assert doc.ocr_engine == "fake-ocr 1.0"
    assert [(p.page, p.method, p.text, p.ocr_confidence) for p in doc.pages] == [
        (i, "ocr", f"OCR TEXT {i}", 88.5) for i in range(1, len(gold) + 1)
    ]


def test_mixed_pdf_and_threshold(tmp_path: Path) -> None:
    """Page 1 has text, page 2 is an image, page 3 has only a page number (below threshold)."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter, invariant=1)
    c.drawString(72, 720, "Results reviewed with the patient today in clinic.")
    c.showPage()
    img = Image.new("L", (600, 200), 255)
    c.drawImage(ImageReader(img), 72, 500, width=300, height=100)
    c.showPage()
    c.drawString(300, 40, "3")
    c.showPage()
    c.save()
    ocr = FakeOcr()
    doc = ingest_pdf("x_001", "note", buf.getvalue(), SETTINGS, ocr)
    assert [p.method for p in doc.pages] == ["text_layer", "ocr", "ocr"]
    assert doc.pages[0].text == "Results reviewed with the patient today in clinic."
    assert doc.text_by_page[2] == "OCR TEXT 1"


def test_mean_word_confidence(tmp_path: Path) -> None:
    tsv = tmp_path / "o.tsv"
    cols = "level page_num block_num par_num line_num word_num left top width height conf text"
    header = cols.replace(" ", "\t")
    rows = [
        "1\t1\t0\t0\t0\t0\t0\t0\t10\t10\t-1\t",
        "5\t1\t1\t1\t1\t1\t0\t0\t5\t5\t90\tAHI",
        "5\t1\t1\t1\t1\t2\t0\t0\t5\t5\t80.5\t23.4",
        "5\t1\t1\t1\t1\t3\t0\t0\t5\t5\t70\t ",
    ]
    tsv.write_text("\n".join([header, *rows]) + "\n")
    assert _mean_word_confidence(tsv) == 85.25
    tsv.write_text(header + "\n")
    assert _mean_word_confidence(tsv) is None


@pytest.mark.skipif(shutil.which(SETTINGS.tesseract_cmd) is None, reason="tesseract not installed")
def test_tesseract_reads_a_scanned_page(tmp_path: Path) -> None:
    data, gold = _pdf_bytes(tmp_path, scanned=True)
    ocr = TesseractOcr(SETTINGS)
    doc = ingest_pdf("note_001", "office_note", data, SETTINGS, ocr)
    assert doc.ocr_engine is not None and doc.ocr_engine.startswith("tesseract")
    assert doc.pages[0].method == "ocr" and (doc.pages[0].ocr_confidence or 0) > 50
    assert cer(doc.pages[0].text, gold[0]) < 0.15


def test_ingest_case_uses_cache(tmp_path: Path) -> None:
    case = tmp_path / "case_001"
    case.mkdir()
    data, _ = _pdf_bytes(tmp_path, scanned=True)
    (case / "note_001.pdf").write_bytes(data)
    (case / "case.json").write_text(
        '{"documents": [{"doc_id": "note_001", "file": "note_001.pdf", "type": "office_note"}]}'
    )
    cache = tmp_path / "cache"
    ocr = FakeOcr()
    first = ingest_case(case, SETTINGS, ocr, cache)
    second = ingest_case(case, SETTINGS, ocr, cache)
    assert first == second and ocr.calls == 1
    other = SETTINGS.model_copy(update={"ocr_dpi": 200})
    ingest_case(case, other, ocr, cache)
    assert ocr.calls == 2  # different settings, different cache entry
    assert len(list(cache.iterdir())) == 2
