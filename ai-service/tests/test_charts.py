"""Synthetic multi-page charts (PLAN.md Phase 3 Task 1): labels trace to page text, PHI is
recorded and kept out of quotes, the split is frozen, and PDFs render with or without text."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pypdfium2 as pdfium
import pytest

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import validate_evidence
from evals.charts import ChartCase, Span
from evals.generators.charts import CHARTS, DEFAULT_SEED, HELD_OUT, generate, render, verify


@cache
def _cases() -> tuple[ChartCase, ...]:
    return tuple(generate(DEFAULT_SEED))


def _text(case: ChartCase, span: Span) -> str:
    doc = next(d for d in case.documents if d.doc_id == span.doc_id)
    return doc.page_texts[span.page - 1][span.start : span.end]


def test_generation_matches_the_frozen_split() -> None:
    frozen = verify()
    assert frozen["splits"]["dev"]["count"] == 12
    assert frozen["splits"]["test"]["count"] == 8
    assert len(_cases()) == len(CHARTS) == 20


def test_every_quote_and_phi_span_is_the_page_text() -> None:
    for case in _cases():
        spans = [q for f in case.expected.values() for q in f.quotes]
        spans += [s for group in case.conflicts.values() for s in group] + list(case.phi)
        assert spans
        for span in spans:
            assert _text(case, span) == span.text, (case.id, span)


def test_every_label_passes_the_validators_unchanged() -> None:
    for case in _cases():
        source = "\n".join(t for d in case.documents for t in d.page_texts)
        raw: dict[str, object] = {
            f: {"value": v.value, "quote": v.quotes[0].text if v.quotes else ""}
            for f, v in case.expected.items()
        }
        raw["warnings"] = [w.model_dump(mode="json") for w in case.expected_warnings]
        out = validate_evidence(raw, source, LUMBAR_ESI)
        got = out.evidence.model_dump(mode="json")
        assert {f: got[f]["value"] for f in case.expected} == {
            f: v.value for f, v in case.expected.items()
        }, case.id
        assert [i.code for i in out.issues if i.code != "scope_match_corrected"] == [], case.id


def test_quotes_never_overlap_phi() -> None:
    for case in _cases():
        quotes = [q for f in case.expected.values() for q in f.quotes]
        quotes += [s for group in case.conflicts.values() for s in group]
        for p in case.phi:
            for q in quotes:
                if (q.doc_id, q.page) == (p.doc_id, p.page):
                    assert p.end <= q.start or p.start >= q.end, (case.id, p, q)
            assert all(p.text not in q.text for q in quotes), (case.id, p)


def test_every_chart_is_three_to_eight_pages_with_phi() -> None:
    for case in _cases():
        assert 3 <= case.pages <= 8, case.id
        assert {p.entity for p in case.phi} >= {"PERSON", "DATE_OF_BIRTH", "MRN"}, case.id


def test_held_out_formats_appear_only_in_test() -> None:
    for case in _cases():
        types = {d.doc_type for d in case.documents}
        if case.split == "dev":
            assert not case.held_out_formats, case.id
            assert "pt_log" not in types and "fax_cover" not in types, case.id
    test_formats = {f for c in _cases() if c.split == "test" for f in c.held_out_formats}
    assert test_formats == set(HELD_OUT)


def test_conflicts_are_unknown_and_agreements_carry_every_quote() -> None:
    variants = {c.variant for c in _cases()}
    assert {"conflict_pt", "conflict_symptoms", "agreement", "absent", "negated"} <= variants
    for case in _cases():
        for field, spans in case.conflicts.items():
            assert case.expected[field].value is None, (case.id, field)
            assert len({s.doc_id for s in spans}) >= 2, (case.id, field)
            assert any(w.code == "CONFLICT" and w.field == field for w in case.expected_warnings)
        if case.variant == "agreement":
            pt = case.expected["physicalTherapyWeeks"]
            assert pt.value is not None and len({q.doc_id for q in pt.quotes}) == 2, case.id
        if case.variant == "out_of_scope":
            assert case.expected["scopeMatch"].value is False, case.id


def test_scanned_pdfs_have_no_text_layer_and_text_pdfs_carry_the_page_text(
    tmp_path: Path,
) -> None:
    # chart-14: text documents plus a fax cover and a scanned referral (held out)
    case = next(c for c in _cases() if c.id == "chart-14")
    render([case], DEFAULT_SEED, tmp_path)
    scanned = [d for d in case.documents if d.scanned]
    assert scanned
    for doc in case.documents:
        pdf = pdfium.PdfDocument(tmp_path / case.id / f"{doc.doc_id}.pdf")
        try:
            assert len(pdf) == len(doc.page_texts), doc.doc_id
            for page, expected in zip(pdf, doc.page_texts, strict=True):
                text = page.get_textpage().get_text_range()
                if doc.scanned:
                    assert text.strip() == "", doc.doc_id
                else:
                    words = expected.split()
                    assert text.split() == words, doc.doc_id
        finally:
            pdf.close()


@pytest.mark.parametrize("case_id", ["chart-05", "chart-18"])
def test_absent_charts_have_no_referral(case_id: str) -> None:
    case = next(c for c in _cases() if c.id == case_id)
    assert case.variant == "absent"
    assert "referral" not in {d.doc_type for d in case.documents}
