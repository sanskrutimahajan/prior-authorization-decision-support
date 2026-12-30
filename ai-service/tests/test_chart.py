"""Multi-document charts (PLAN.md Phase 3 Task 5): merging rules, OCR quote snapping, per-document
extraction with redaction and pages, and the PDF eval's scoring. No model calls."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from app.chart import (
    ChartEvidence,
    DocumentEvidence,
    OcrQuoteSnapper,
    SourcedQuote,
    extract_document,
    reconcile,
)
from app.config import Settings
from app.ingest.pdf import IngestedDocument, PageText
from app.schemas.evidence import EVIDENCE_FIELDS, EvidenceExtraction
from app.schemas.extraction import ExtractResult, RunInfo
from evals import run_charts
from evals.generators.charts import DEFAULT_SEED, generate
from tests.fakes import FakeModel, reply

SETTINGS = Settings(_env_file=None)
RUN = RunInfo(
    provider="azure",
    prompt_version="extract_v3",
    prompt_sha256="0" * 64,
    model="fake",
    deployment="fake",
    attempts=1,
    prompt_tokens=1,
    completion_tokens=1,
    latency_ms=1.0,
    cost_usd=None,
)


def _evidence(
    values: dict[str, Any], warnings: list[dict[str, Any]] | None = None
) -> EvidenceExtraction:
    data: dict[str, Any] = {k: {"value": None, "quote": ""} for k in EVIDENCE_FIELDS}
    for k, v in values.items():
        data[k] = {"value": v, "quote": f"{k} is {v}."}
    data["warnings"] = warnings or []
    return EvidenceExtraction.model_validate(data)


def _doc(
    doc_id: str, values: dict[str, Any], warnings: list[dict[str, Any]] | None = None
) -> DocumentEvidence:
    ev = _evidence(values, warnings)
    quotes = {
        k: SourcedQuote(doc_id=doc_id, page=1, quote=f"{k} is {v}.") for k, v in values.items()
    }
    result = ExtractResult(status="ok", evidence=ev, issues=[], errors=[], run=RUN)
    return DocumentEvidence(doc_id=doc_id, doc_type="note", result=result, quotes=quotes)


def _failed(doc_id: str) -> DocumentEvidence:
    result = ExtractResult(
        status="needs_manual_entry", evidence=None, issues=[], errors=["x"], run=RUN
    )
    return DocumentEvidence(doc_id=doc_id, doc_type="note", result=result, quotes={})


# --- reconcile ------------------------------------------------------------------------------


def test_agreement_keeps_every_quote_and_disagreement_is_a_conflict() -> None:
    chart = reconcile(
        [
            _doc("a", {"physicalTherapyWeeks": 6.0, "symptomsDurationMonths": 4.0}),
            _doc("b", {"physicalTherapyWeeks": 6.0, "symptomsDurationMonths": 9.0}),
            _doc("c", {"imagingAvailable": True}),
        ]
    )
    pt = chart.fields["physicalTherapyWeeks"]
    assert pt.value == 6.0 and [q.doc_id for q in pt.quotes] == ["a", "b"]
    sx = chart.fields["symptomsDurationMonths"]
    assert sx.value is None and len(sx.quotes) == 2
    (conflict,) = [w for w in chart.warnings if w.code == "CONFLICT"]
    assert conflict.field == "symptomsDurationMonths" and conflict.doc_ids == ["a", "b"]
    assert "4.0 (a p.1)" in conflict.message and "9.0 (b p.1)" in conflict.message
    assert chart.fields["imagingAvailable"].value is True


def test_true_and_false_conflict_and_a_conflict_inside_one_document_counts() -> None:
    chart = reconcile(
        [
            _doc("a", {"medicationTrial": True}),
            _doc("b", {"medicationTrial": False}),
            _doc("c", {}, [{"code": "CONFLICT", "field": "physicalTherapyWeeks", "message": "m"}]),
        ]
    )
    assert chart.fields["medicationTrial"].value is None
    assert {w.field for w in chart.warnings if w.code == "CONFLICT"} == {
        "medicationTrial", "physicalTherapyWeeks"
    }  # fmt: skip


def test_names_come_from_the_first_document_and_scope_is_recomputed() -> None:
    lumbar = {"diagnosis": "Lumbar radiculopathy", "treatment": "Lumbar epidural steroid injection"}
    chart = reconcile(
        [_doc("a", lumbar), _doc("b", {"diagnosis": "low back pain", "treatment": "MRI"})]
    )
    assert chart.fields["diagnosis"].value == "Lumbar radiculopathy"
    assert [q.doc_id for q in chart.fields["diagnosis"].quotes] == ["a"]
    assert chart.fields["scopeMatch"].value is True
    assert not [w for w in chart.warnings if w.field == "scopeMatch"]
    facet = reconcile([_doc("a", {**lumbar, "treatment": "Lumbar facet joint injection"})])
    assert facet.fields["scopeMatch"].value is False
    assert [w.code for w in facet.warnings] == ["UNSUPPORTED_SCOPE"]
    assert reconcile([_doc("a", {})]).warnings[0].code == "SCOPE_UNDETERMINED"


def test_missing_value_warnings_only_when_no_document_has_a_value() -> None:
    mention = [{"code": "MENTIONED_NO_VALUE", "field": "physicalTherapyWeeks", "message": "m"}]
    kept = reconcile([_doc("a", {}, mention), _doc("b", {})])
    assert ("MENTIONED_NO_VALUE", "physicalTherapyWeeks", ["a"]) in [
        (w.code, w.field, w.doc_ids) for w in kept.warnings
    ]
    dropped = reconcile([_doc("a", {}, mention), _doc("b", {"physicalTherapyWeeks": 8.0})])
    assert "MENTIONED_NO_VALUE" not in {w.code for w in dropped.warnings}


def test_failed_documents_are_listed_and_injection_is_kept() -> None:
    inj = [{"code": "INJECTION_DETECTED", "field": None, "message": "m"}]
    chart = reconcile([_doc("a", {}, inj), _failed("b")])
    assert chart.needs_manual_entry == ["b"]
    assert [w.doc_ids for w in chart.warnings if w.code == "INJECTION_DETECTED"] == [["a"]]


# --- OCR quote snapping ---------------------------------------------------------------------

PAGE = "Note.\nCompleted 6 weeks of physical therapv withont relief."  # OCR misreads
QUOTE = "Completed 6 weeks of physical therapy without relief."


def _answer(quote: str) -> str:
    data: dict[str, Any] = {k: {"value": None, "quote": ""} for k in EVIDENCE_FIELDS}
    data["physicalTherapyWeeks"] = {"value": 6, "quote": quote}
    return json.dumps({**data, "warnings": []})


@pytest.mark.parametrize(("method", "snapped"), [("ocr", True), ("text_layer", False)])
def test_near_quotes_snap_to_the_page_text_on_ocr_pages_only(method: str, snapped: bool) -> None:
    page = PageText(page=1, text=PAGE, method="ocr" if method == "ocr" else "text_layer")
    snapper = OcrQuoteSnapper(FakeModel([reply(_answer(QUOTE))]), PAGE, [page], 0.10)
    out = json.loads(snapper.complete_json([], {}, "s").content or "")
    expected = "Completed 6 weeks of physical therapv withont relief." if snapped else QUOTE
    assert out["physicalTherapyWeeks"]["quote"] == expected
    assert snapper.approximate == ({"physicalTherapyWeeks"} if snapped else set())


def test_extract_document_redacts_snaps_and_places_quotes_on_pages() -> None:
    pages = [
        PageText(
            page=1, text="Patient: Riley Vance   DOB: 01/02/1981\nHeader.", method="text_layer"
        ),
        PageText(page=2, text="Patient: Riley Vance\n" + PAGE, method="ocr"),
    ]
    doc = IngestedDocument(doc_id="d", doc_type="pt_note", source_sha256="0" * 64, pages=pages)
    model = FakeModel([reply(_answer(QUOTE))])
    out = extract_document(doc, model, SETTINGS)
    assert "Riley Vance" not in json.dumps(model.calls) and "01/02/1981" not in json.dumps(
        model.calls
    )
    assert out.result.evidence is not None
    assert out.result.evidence.physicalTherapyWeeks.value == 6
    q = out.quotes["physicalTherapyWeeks"]
    assert (q.page, q.approximate) == (2, True)
    assert q.quote == "Completed 6 weeks of physical therapv withont relief."


# --- eval scoring ---------------------------------------------------------------------------


def _gold_chart(case_id: str) -> tuple[Any, ChartEvidence]:
    """A chart answer equal to the labels, to check that scoring gives full marks."""
    case = next(c for c in generate(DEFAULT_SEED) if c.id == case_id)
    fields = {
        k: {
            "value": v.value,
            "quotes": [{"doc_id": q.doc_id, "page": q.page, "quote": q.text} for q in v.quotes],
        }
        for k, v in case.expected.items()
    }
    warnings: list[dict[str, Any]] = [
        {"code": w.code, "field": w.field, "doc_ids": [], "message": ""}
        for w in case.expected_warnings
    ]
    return case, ChartEvidence.model_validate(
        {"fields": fields, "warnings": warnings, "needs_manual_entry": []}
    )


@pytest.mark.parametrize("case_id", ["chart-06", "chart-07", "chart-09"])
def test_labels_score_full_marks(case_id: str) -> None:
    case, chart = _gold_chart(case_id)
    s = run_charts.score_pdf(case, chart)
    assert s["correct"] == s["fields"] == 10
    assert s["traced"] == s["provenance_fields"] and s["all_sources"] == s["multi_source_fields"]
    assert s["conflicts_found"] == s["conflicts"] and s["false_conflicts"] == 0


def test_check_targets_supports_minimums_and_the_baseline_gap() -> None:
    summary = {"all": {"pdf": {"accuracy": 0.9}, "pasted": {"accuracy": 0.93}}}
    out = run_charts.check_targets(
        summary,
        [{"metric": "accuracy", "min": 0.85}, {"metric": "accuracy", "max_below": 0.02}],
    )
    assert [t["met"] for t in out] == [True, False]


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract is not installed")
def test_run_offline_with_an_empty_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_charts, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(run_charts, "BUILD", tmp_path / "build")
    monkeypatch.setattr(run_charts, "ingest_chart", _ingest_into(tmp_path))
    empty = json.dumps(
        {**{k: {"value": None, "quote": ""} for k in EVIDENCE_FIELDS}, "warnings": []}
    )
    model = FakeModel([reply(empty)] * 60)
    settings = Settings(_env_file=None, ingest_cache_dir=tmp_path / "ingest")
    result = run_charts.run("dev", model, settings, max_calls=60, max_tokens=10**6)
    # after redaction some documents are identical across charts, so their replies are cached
    assert result["run"]["new_calls"] + result["run"]["cached_replies"] == 56
    assert len(result["charts"]) == 12
    assert result["summary"]["all"]["pdf"]["accuracy"] is not None
    assert "held_out_formats" not in result["summary"]


def _ingest_into(tmp_path: Path) -> Any:
    original = run_charts.ingest_chart

    def ingest(case: Any, settings: Settings) -> list[IngestedDocument]:
        return original(case, settings, tmp_path / "build")

    return ingest


def test_quotes_map_back_to_the_original_text_by_position() -> None:
    page = PageText(
        page=1,
        text="Patient: Riley Vance   DOB: 01/02/1981\nRiley Vance reports pain for 9 months.",
        method="text_layer",
    )
    doc = IngestedDocument(doc_id="d", doc_type="note", source_sha256="0" * 64, pages=[page])
    data: dict[str, Any] = {k: {"value": None, "quote": ""} for k in EVIDENCE_FIELDS}
    data["symptomsDurationMonths"] = {"value": 9, "quote": "<PERSON_1> reports pain for 9 months."}
    model = FakeModel([reply(json.dumps({**data, "warnings": []}))])
    out = extract_document(doc, model, SETTINGS)
    q = out.quotes["symptomsDurationMonths"]
    assert q.quote == "Riley Vance reports pain for 9 months."
    assert (q.page, q.line) == (1, 2)
    assert isinstance(out.result.evidence, EvidenceExtraction)
    assert out.result.evidence.symptomsDurationMonths.quote == q.quote
