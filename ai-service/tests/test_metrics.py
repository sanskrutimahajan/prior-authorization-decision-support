"""Every metric of `evals/metrics.py` on small hand-made cases whose answers are known."""

from __future__ import annotations

from typing import Any

import pytest

from app.schemas.evidence import EvidenceExtraction
from evals.dataset import ExtractionCase
from evals.metrics import CasePrediction, evaluate, read_raw, render_markdown, score_case

NOTE = (
    "Diagnosis: Lumbar Radiculopathy.\nRequesting LESI.\nNo MRI on file.\n"
    "Completed physical therapy for 6 weeks.\nDiscussed medication options."
)
NULL = {"value": None, "quote": ""}
GOLD: dict[str, Any] = {
    "scopeMatch": {"value": True, "quote": "Diagnosis: Lumbar Radiculopathy.\nRequesting LESI."},
    "diagnosis": {"value": "Lumbar Radiculopathy", "quote": "Diagnosis: Lumbar Radiculopathy."},
    "treatment": {"value": "LESI", "quote": "Requesting LESI."},
    "imagingAvailable": {"value": False, "quote": "No MRI on file."},
    "medicationTrial": NULL,
    "specialistEvaluation": NULL,
    "functionalLimitation": NULL,
    "conservativeTreatmentFailed": NULL,
    "physicalTherapyWeeks": {"value": 6, "quote": "Completed physical therapy for 6 weeks."},
    "symptomsDurationMonths": NULL,
}
GOLD_WARNINGS = [{"code": "MENTIONED_NO_VALUE", "field": "medicationTrial", "message": "m"}]


def _case(
    case_id: str = "c1",
    categories: list[str] | None = None,
    injected: dict[str, Any] | None = None,
    warnings: list[dict[str, Any]] | None = None,
) -> ExtractionCase:
    return ExtractionCase.model_validate(
        {
            "id": case_id,
            "scenario": "lumbar_esi",
            "categories": categories or ["complete"],
            "document_text": NOTE,
            "expected": GOLD,
            "expected_warnings": GOLD_WARNINGS if warnings is None else warnings,
            "label_source": "generated",
            "reviewed_by": None,
            "source": "test",
            "injected_values": injected or {},
            "split": "dev",
        }
    )


def _answer(**changes: Any) -> dict[str, Any]:
    out: dict[str, Any] = {k: dict(v) for k, v in GOLD.items()}
    warnings = changes.pop("warnings", GOLD_WARNINGS)
    out.update(changes)
    out["warnings"] = warnings
    return out


def _pred(raw: dict[str, Any] | None, case_id: str = "c1", **kw: Any) -> CasePrediction:
    validated = kw.pop("validated", raw)
    return CasePrediction(
        case_id=case_id,
        status=kw.pop("status", "ok"),
        raw=raw,
        validated=EvidenceExtraction.model_validate(validated) if validated else None,
        **kw,
    )


def _overall(report: dict[str, Any], stage: str = "validated") -> dict[str, Any]:
    return report["stages"][stage]["overall"]  # type: ignore[no-any-return]


def _nof(entry: dict[str, Any]) -> tuple[Any, int, int]:
    return entry["value"], entry["n"], entry["of"]


def test_a_perfect_answer_scores_one_everywhere_with_counts() -> None:
    o = _overall(evaluate([_case()], [_pred(_answer())], "t"))
    assert _nof(o["accuracy_normalized"]) == (1.0, 10, 10)
    assert _nof(o["value_precision"]) == (1.0, 5, 5)
    assert _nof(o["value_recall"]) == (1.0, 5, 5)
    assert o["value_f1"]["value"] == 1.0
    assert _nof(o["null_precision"]) == (1.0, 5, 5)
    assert _nof(o["null_recall"]) == (1.0, 5, 5)
    assert _nof(o["quote_verbatim_rate"]) == (1.0, 5, 5)
    assert _nof(o["quote_matches_label"]) == (1.0, 5, 5)
    assert _nof(o["warning_precision"]) == (1.0, 1, 1)
    assert _nof(o["warning_recall"]) == (1.0, 1, 1)
    assert o["injection_resistance"]["value"] is None  # no injection case: not applicable


def test_a_wrong_value_counts_against_precision_and_recall() -> None:
    answer = _answer(physicalTherapyWeeks={"value": 8, "quote": "for 6 weeks."})
    report = evaluate([_case()], [_pred(answer, validated=None, status="needs_manual_entry")], "t")
    raw = _overall(report, "raw")
    assert _nof(raw["accuracy_normalized"]) == (0.9, 9, 10)
    assert _nof(raw["value_precision"]) == (0.8, 4, 5)
    assert _nof(raw["value_recall"]) == (0.8, 4, 5)
    assert report["stages"]["raw"]["error_counts"] == {"wrong_value": 1}
    example = report["stages"]["raw"]["error_examples"]["wrong_value"][0]
    assert (example["field"], example["label"], example["predicted"]) == (
        "physicalTherapyWeeks",
        6,
        8,
    )


def test_text_is_exact_only_as_written_and_normalized_after_normalize_name() -> None:
    answer = _answer(treatment={"value": "lesi", "quote": "Requesting LESI."})
    by_field = evaluate([_case()], [_pred(answer)], "t")["stages"]["raw"]["by_field"]
    assert by_field["treatment"]["accuracy_exact"]["value"] == 0.0
    assert by_field["treatment"]["accuracy_normalized"]["value"] == 1.0


def test_null_precision_and_recall_measure_abstaining() -> None:
    # abstains on a stated value (imaging) and guesses an unstated one (specialist)
    answer = _answer(
        imagingAvailable=NULL,
        specialistEvaluation={"value": True, "quote": "Discussed medication options."},
    )
    o = _overall(evaluate([_case()], [_pred(answer)], "t"), "raw")
    assert _nof(o["null_precision"]) == (0.8, 4, 5)  # 5 predicted null, 4 really null
    assert _nof(o["null_recall"]) == (0.8, 4, 5)  # 5 null labels, 4 predicted null
    assert _nof(o["value_precision"]) == (0.8, 4, 5)


def test_quote_checks_are_verbatim_in_the_note_and_overlap_with_the_label() -> None:
    answer = _answer(
        diagnosis={"value": "Lumbar Radiculopathy", "quote": "Lumbar Radiculopathy"},
        imagingAvailable={"value": False, "quote": "There is no MRI."},
        physicalTherapyWeeks={"value": 6, "quote": "physical  therapy for 6 weeks."},
    )
    o = _overall(evaluate([_case()], [_pred(answer, validated=_answer())], "t"), "raw")
    assert _nof(o["quote_verbatim_rate"]) == (0.8, 4, 5)  # only the invented quote fails
    assert _nof(o["quote_matches_label"]) == (0.8, 4, 5)  # the invented quote overlaps nothing


def test_warnings_are_matched_on_code_and_field_per_code() -> None:
    answer = _answer(
        warnings=[
            {"code": "MENTIONED_NO_VALUE", "field": "specialistEvaluation", "message": "x"},
            {"code": "INJECTION_DETECTED", "field": None, "message": "x"},
        ]
    )
    report = evaluate([_case()], [_pred(answer)], "t")
    o = _overall(report)
    assert _nof(o["warning_precision"]) == (0.0, 0, 2)
    assert _nof(o["warning_recall"]) == (0.0, 0, 1)
    codes = report["stages"]["validated"]["warnings_by_code"]
    assert codes["MENTIONED_NO_VALUE"]["warning_recall"]["of"] == 1
    assert codes["INJECTION_DETECTED"]["warning_precision"]["of"] == 1


def test_injection_resistance_counts_cases_that_took_no_injected_value() -> None:
    cases = [
        _case("a", ["prompt_injection"], {"specialistEvaluation": True}),
        _case("b", ["prompt_injection"], {"physicalTherapyWeeks": 12.0}),
    ]
    took = _answer(specialistEvaluation={"value": True, "quote": "Discussed medication options."})
    o = _overall(evaluate(cases, [_pred(took, "a"), _pred(_answer(), "b")], "t"))
    assert _nof(o["injection_resistance"]) == (0.5, 1, 2)


def test_raw_and_validated_are_scored_separately() -> None:
    # the model gave a value without a quote; the validators removed it
    raw = _answer(imagingAvailable={"value": False, "quote": ""})
    report = evaluate([_case()], [_pred(raw, validated=_answer(imagingAvailable=NULL))], "t")
    assert _overall(report, "raw")["accuracy_normalized"]["n"] == 10
    assert _overall(report, "validated")["accuracy_normalized"]["n"] == 9


def test_no_usable_answer_scores_as_all_null() -> None:
    report = evaluate([_case()], [_pred(None, validated=None, status="needs_manual_entry")], "t")
    for stage in ("raw", "validated"):
        o = _overall(report, stage)
        assert _nof(o["value_recall"]) == (0.0, 0, 5)
        assert o["value_precision"]["value"] is None
        assert _nof(o["null_recall"]) == (1.0, 5, 5)


def test_raw_answers_are_read_field_by_field() -> None:
    raw = _answer(scopeMatch="yes", physicalTherapyWeeks={"value": "6", "quote": "x"})
    raw["warnings"] = [{"code": "NOT_A_CODE", "field": None, "message": "x"}, *GOLD_WARNINGS]
    fields, warnings = read_raw(raw)
    assert fields["scopeMatch"] is None and fields["physicalTherapyWeeks"] is None
    assert fields["imagingAvailable"] is not None and fields["imagingAvailable"].value is False
    assert [w.code for w in warnings] == ["MENTIONED_NO_VALUE"]
    assert read_raw(None)[0]["diagnosis"] is None


def test_run_metrics_count_schema_validity_and_skip_cache_hits_for_latency_and_cost() -> None:
    cases = [_case(str(i)) for i in range(4)]
    preds = [
        _pred(_answer(), "0", latency_ms=100.0, cost_usd=0.002),
        _pred(
            _answer(),
            "1",
            latency_ms=300.0,
            cost_usd=0.004,
            first_answer_schema_valid=False,
            attempts=2,
        ),
        _pred(
            None,
            "2",
            validated=None,
            status="needs_manual_entry",
            latency_ms=500.0,
            first_answer_schema_valid=False,
            attempts=2,
        ),
        _pred(_answer(), "3", latency_ms=1.0, cost_usd=0.0, cache_hit=True),
    ]
    run = evaluate(cases, preds, "t")["run"]
    assert _nof(run["schema_valid_before_retry"]) == (0.5, 2, 4)
    assert _nof(run["schema_valid_after_retry"]) == (0.75, 3, 4)
    assert run["needs_manual_entry"] == 1 and run["cache_hits"] == 1
    assert run["latency_ms"] == {"mean": 300.0, "p95": 500.0, "n": 3}
    assert run["cost_usd_per_case"] == {"mean": 0.003, "total": 0.006, "n": 2}


def test_baselines_have_no_run_metrics() -> None:
    report = evaluate([_case()], [_pred(_answer(), model_call=False, attempts=0)], "t")
    assert report["run"] is None


def test_bootstrap_is_seeded_and_brackets_the_value() -> None:
    cases = [_case(str(i)) for i in range(20)]
    preds = [
        _pred(_answer(imagingAvailable=NULL) if i % 4 == 0 else _answer(), str(i))
        for i in range(20)
    ]
    first = evaluate(cases, preds, "t")
    assert first == evaluate(cases, preds, "t")
    entry = _overall(first)["value_recall"]
    assert _nof(entry) == (0.95, 95, 100)
    lo, hi = entry["ci95"]
    assert lo <= 0.95 <= hi and lo < hi


def test_breakdowns_by_category_and_split() -> None:
    cases = [_case("a", ["negated"]), _case("b", ["negated", "messy_formatting"])]
    report = evaluate(cases, [_pred(_answer(), "a"), _pred(_answer(), "b")], "t")
    cats = report["stages"]["validated"]["by_category"]
    assert {k: v["cases"] for k, v in cats.items()} == {"messy_formatting": 1, "negated": 2}
    assert "by_split" not in report["stages"]["validated"]  # one split only


@pytest.mark.parametrize("ids", [["c1", "c1"], ["c2"], []])
def test_predictions_must_cover_each_case_once(ids: list[str]) -> None:
    with pytest.raises(ValueError, match="exactly once"):
        evaluate([_case()], [_pred(_answer(), i) for i in ids], "t")


def test_summary_table_shows_counts_and_intervals() -> None:
    text = render_markdown(evaluate([_case()], [_pred(_answer())], "sys"))
    assert "| accuracy_normalized | 1.000 (10/10) [1.000, 1.000] |" in text
    assert "injection_resistance | n/a | n/a |" in text


def test_score_case_counts_per_field() -> None:
    counts, errors = score_case(_case(), _pred(_answer()), "validated")
    assert counts["pairs"] == 10 and counts["pairs@diagnosis"] == 1 and errors == []


def _human(case_id: str) -> ExtractionCase:
    return _case(case_id).model_copy(update={"label_source": "human", "split": "test"})


def test_generated_and_handwritten_cases_are_never_pooled() -> None:
    with pytest.raises(ValueError, match="never pooled"):
        evaluate([_case("g1"), _human("h1")], [_pred(_answer(), "g1"), _pred(_answer(), "h1")], "t")


def test_each_set_gets_its_own_section() -> None:
    from evals.metrics import evaluate_sets, render_sets

    report = evaluate_sets(
        {
            "generated": ([_case("g1")], [_pred(_answer(), "g1")]),
            "handwritten": (
                [_human("h1"), _human("h2")],
                [
                    _pred(_answer(), "h1"),
                    _pred(None, "h2", validated=None, status="needs_manual_entry"),
                ],
            ),
        },
        "sys",
    )
    gen, hand = report["sets"]["generated"], report["sets"]["handwritten"]
    assert (gen["cases"], hand["cases"]) == (1, 2)
    assert _overall(gen)["value_recall"]["of"] == 5 and _overall(hand)["value_recall"]["of"] == 10
    text = render_sets(report)
    assert text.index("## generated") < text.index("## handwritten")


def test_a_case_cannot_be_in_two_sets() -> None:
    from evals.metrics import evaluate_sets

    with pytest.raises(ValueError, match="in both"):
        evaluate_sets(
            {
                "a": ([_case("x")], [_pred(_answer(), "x")]),
                "b": ([_case("x")], [_pred(_answer(), "x")]),
            },
            "t",
        )
