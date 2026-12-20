"""Paged document layout: offsets survive wrapping and pagination; PDFs draw the page text."""

from __future__ import annotations

import random
from pathlib import Path

import pypdfium2 as pdfium
import pytest

from priorauth_datagen.paged import (
    GEOMETRIES,
    Ev,
    PagedDoc,
    layout,
    render_scanned_pdf,
    render_text_pdf,
)


def _doc(n_filler: int = 80) -> tuple[PagedDoc, dict[str, object]]:
    d = PagedDoc("report_001", "sleep_report")
    ((), (dob,)) = d.set_header(("Clinic",), ("DOB: ", Ev("1/2/60")))
    d.add("REPORT", style="title")
    for i in range(n_filler):
        d.add(f"Filler {i}: a sentence long enough that it wraps across the line at least once.")
    (idx,) = d.add("The study showed an AHI of ", Ev("23.4 events per hour"), " overall.")
    (cell,) = d.row("AHI", Ev("23.4 /h"))
    return d, {"dob": dob, "idx": idx, "cell": cell}


def test_offsets_hold_after_wrap_and_pagination() -> None:
    d, a = _doc()
    laid = layout(d, GEOMETRIES["large"])
    assert len(laid.page_texts) >= 2
    dob_pages = laid.locate(a["dob"])  # type: ignore[arg-type]
    assert [p for p, _, _ in dob_pages] == list(range(1, len(laid.page_texts) + 1))
    for key, expected in (("idx", "23.4 events per hour"), ("cell", "23.4 /h"), ("dob", "1/2/60")):
        for page, s, e in laid.locate(a[key]):  # type: ignore[arg-type]
            assert laid.page_texts[page - 1][s:e] == expected


def test_a_logical_line_never_splits_across_pages() -> None:
    d, _ = _doc()
    laid = layout(d, GEOMETRIES["courier"])
    joined = "\n".join(laid.page_texts)
    for ln in d.lines:
        if ln.text:
            assert any(
                ln.text == " ".join(t.split("\n")) or ln.text in " ".join(t.split("\n"))
                for t in laid.page_texts
            ), ln.text
    assert "Filler 0" in joined


def test_too_wide_row_falls_back_to_text() -> None:
    d = PagedDoc("pl_001", "problem_list")
    d.row(
        "A very long problem name that cannot possibly fit inside one third of the page",
        "2019",
        "Active",
    )
    laid = layout(d, GEOMETRIES["helvetica"])
    styles = {ln.style for ln in laid.pages[0]}
    assert "row" not in styles


def test_characters_outside_latin1_fail_loudly() -> None:
    d = PagedDoc("x_001", "note")
    d.add("AHI ≥ 15")
    with pytest.raises(UnicodeEncodeError):
        layout(d, GEOMETRIES["helvetica"])


def test_text_pdf_draws_page_text_and_scan_has_none(tmp_path: Path) -> None:
    d, _ = _doc(n_filler=5)
    laid = layout(d, GEOMETRIES["times"], fax_line="FAX P.{i}/{n}")
    assert laid.page_texts[0].startswith("FAX P.1/1\nClinic\nDOB: 1/2/60")
    render_text_pdf(laid, tmp_path / "t.pdf")
    pdf = pdfium.PdfDocument(str(tmp_path / "t.pdf"))
    assert " ".join(pdf[0].get_textpage().get_text_range().split()) == " ".join(
        laid.page_texts[0].split()
    )
    pdf.close()
    render_scanned_pdf(laid, tmp_path / "s1.pdf", random.Random(1))
    render_scanned_pdf(laid, tmp_path / "s2.pdf", random.Random(1))
    assert (tmp_path / "s1.pdf").read_bytes() == (tmp_path / "s2.pdf").read_bytes()
    scan = pdfium.PdfDocument(str(tmp_path / "s1.pdf"))
    assert len(scan) == 1 and scan[0].get_textpage().get_text_range().strip() == ""
    scan.close()
