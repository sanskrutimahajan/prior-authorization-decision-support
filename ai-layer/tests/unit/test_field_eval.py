"""Field-level evaluation: matching rules, evidence quotes, error categories, case-level rates."""

from __future__ import annotations

from typing import Any

from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.extraction import CaseExtraction
from priorauth.schemas.fields import FieldSet
from priorauth_evals.field_eval import _agg, _prf, case_level, needed_fields, score_case, value_key

FS = FieldSet.model_validate(
    {
        "fieldset_version": "t",
        "fields": [
            {
                "id": "score",
                "type": "number",
                "description": "d",
                "doc_types": ["r"],
                "unit": "u",
                "unit_aliases": {"u": 1},
            },
            {"id": "day", "type": "date", "description": "d", "doc_types": ["r"]},
            {
                "id": "signs",
                "type": "findings",
                "description": "d",
                "doc_types": ["r"],
                "categories": {"cough": [], "fever": []},
                "assertions": ["present", "negated"],
            },
        ],
    }
)
PAGE = "Score: 42 u\nDay: 05/08/2026\nDenies fever."


def _key(**over: Any) -> CaseKey:
    def loc(q: str) -> dict[str, Any]:
        s = PAGE.index(q)
        return {"page": 1, "start": s, "end": s + len(q), "quote": q}

    data: dict[str, Any] = {
        "case_id": "c1",
        "checklist_version": "x",
        "generator_version": "g",
        "seed": 1,
        "expected_result": "documentation_complete",
        "criteria": [
            {
                "criterion_id": "X-00",
                "expected": "met",
                "planting": "planted",
                "spans": [{"doc_id": "r1", "start": 0, "end": 1, "page": 1}],
            }
        ],
        "documents": [{"doc_id": "r1", "doc_type": "r", "rendering": "scanned", "pages": [PAGE]}],
        "field_mentions": [
            {
                "field_id": "score",
                "doc_id": "r1",
                "value": 42.0,
                "raw": "Score: 42 u",
                "locations": [loc("Score: 42 u")],
            },
            {
                "field_id": "day",
                "doc_id": "r1",
                "value": "2026-05-08",
                "raw": "05/08/2026",
                "locations": [loc("05/08/2026")],
            },
            {
                "field_id": "signs",
                "doc_id": "r1",
                "value": "fever",
                "assertion": "negated",
                "raw": "Denies fever.",
                "locations": [loc("Denies fever.")],
            },
        ],
        "field_answers": [
            {"field_id": "score", "status": "found", "values": [42.0]},
            {"field_id": "day", "status": "found", "values": ["2026-05-08"]},
            {"field_id": "signs", "status": "found", "values": ["fever|negated"]},
        ],
    }
    data.update(over)
    return CaseKey.model_validate(data)


def _run(values: list[dict[str, Any]], fields: list[dict[str, Any]]) -> CaseExtraction:
    return CaseExtraction.model_validate(
        {
            "case_id": "c1",
            "model": "m",
            "model_digest": "d",
            "prompt_version": "p",
            "fieldset_version": "t",
            "documents": [
                {
                    "doc_id": "r1",
                    "doc_type": "r",
                    "fields_requested": ["score", "day", "signs"],
                    "values": values,
                    "model_output_valid": True,
                    "attempts": 1,
                }
            ],
            "fields": fields,
            "validations": [],
        }
    )


def _ev(q: str) -> dict[str, Any]:
    s = PAGE.index(q)
    return {"doc_id": "r1", "page": 1, "start": s, "end": s + len(q), "quote": q}


def test_matching_quotes_and_categories() -> None:
    values = [
        {
            "field_id": "score",
            "doc_id": "r1",
            "status": "found",
            "raw": "42 u",
            "value": 42.0,
            "evidence": _ev("Score: 42 u"),
        },
        {
            "field_id": "day",
            "doc_id": "r1",
            "status": "found",
            "raw": "2026-05-08",
            "value": "2026-05-08",
            "evidence": _ev("Day: 05/08/2026"),
        },  # normalized match, raw not as written
        {
            "field_id": "signs",
            "doc_id": "r1",
            "status": "found",
            "raw": "fever",
            "value": "fever",
            "assertion": "present",
            "evidence": _ev("Denies fever."),
        },  # wrong assertion
    ]
    units = {u.field_id: u for u in score_case(_key(), _run(values, []), FS)}
    assert (units["score"].tp, units["score"].tp_exact, units["score"].quote_ok) == (1, 1, 1)
    assert (units["day"].tp, units["day"].tp_exact, units["day"].quote_ok) == (1, 0, 1)
    assert (units["signs"].tp, units["signs"].fp, units["signs"].fn) == (0, 1, 1)
    assert units["signs"].categories == ["wrong_value"]
    missed = [
        {"field_id": "score", "doc_id": "r1", "status": "not_found", "flags": ["ungrounded"]},
        {"field_id": "day", "doc_id": "r1", "status": "not_found"},
    ]
    units = {u.field_id: u for u in score_case(_key(), _run(missed, []), FS)}
    assert units["score"].categories == ["missed_rejected:ungrounded"]
    assert units["day"].categories == ["missed_not_reported"]


def test_case_level_rates_and_helpers() -> None:
    key = _key(
        field_answers=[
            {"field_id": "score", "status": "conflicting", "values": [41.0, 42.0]},
            {"field_id": "day", "status": "not_found", "values": []},
            {"field_id": "signs", "status": "found", "values": ["fever|negated"]},
        ]
    )
    run = _run(
        [],
        [
            {"field_id": "score", "status": "conflicting", "values": [42.0, 41.0]},
            {"field_id": "day", "status": "found", "values": ["2026-05-08"]},
            {"field_id": "signs", "status": "found", "values": ["fever|negated"]},
        ],
    )
    lvl = case_level(key, run, needed={"day"})
    assert lvl["conflict_detected"] == [("score", True)]
    assert lvl["not_found_correct"] == [("day", False)]
    assert lvl["missing_evidence_not_found_correct"] == [("day", False)]
    assert [ok for _, ok in lvl["field_correct"]] == [True, False, True]
    assert value_key(6.1) == value_key(6.100001) == "6.10" and value_key("AHI") == "ahi"
    assert value_key("fever", "negated") == "fever|negated"
    assert _prf(0, 0, 0)["f1"] == 0.0 and _prf(3, 1, 1)["precision"] == 0.75


def test_exact_scores_count_inexact_matches_as_errors() -> None:
    values = [
        {
            "field_id": "score",
            "doc_id": "r1",
            "status": "found",
            "raw": "42 u",
            "value": 42.0,
            "evidence": _ev("Score: 42 u"),
        },
        {
            "field_id": "day",
            "doc_id": "r1",
            "status": "found",
            "raw": "2026-05-08",
            "value": "2026-05-08",
            "evidence": _ev("Day: 05/08/2026"),
        },
    ]
    agg = _agg(score_case(_key(), _run(values, []), FS))
    assert (agg["tp"], agg["exact"]["tp"], agg["exact"]["fp"], agg["exact"]["fn"]) == (2, 1, 1, 1)
    assert agg["exact_match_share_of_normalized_matches"] == 0.5


def test_needed_fields_come_from_blocking_criteria(cpap_v12_dir) -> None:  # type: ignore[no-untyped-def]
    from priorauth.policy.checklist import load_checklist

    checklist = load_checklist(cpap_v12_dir / "checklist.json")

    def key_with(verdicts: dict[str, str]) -> CaseKey:
        crit = [
            {
                "criterion_id": c,
                "expected": v,
                "planting": "absent" if v == "missing" else "planted",
                "spans": [] if v == "missing" else [{"doc_id": "d", "start": 0, "end": 1}],
            }
            for c, v in verdicts.items()
        ]
        return _key(criteria=crit)

    base = {f"CPAP-0{i}": "met" for i in range(8)}
    assert needed_fields(key_with(base), checklist) == set()
    absent_eval = needed_fields(key_with({**base, "CPAP-01": "missing"}), checklist)
    assert absent_eval == {"evaluation_visit_date", "sleep_test_date"}
    no_route = needed_fields(
        key_with({**base, "CPAP-04": "missing", "CPAP-05": "missing"}), checklist
    )
    assert {"sleep_symptoms", "comorbid_conditions", "respiratory_event_index"} <= no_route


def test_unusable_mentions_are_scored_apart_from_values() -> None:
    def loc(q: str) -> dict[str, Any]:
        s = PAGE.index(q)
        return {"page": 1, "start": s, "end": s + len(q), "quote": q}

    key = _key(
        field_mentions=[
            {
                "field_id": "day",
                "doc_id": "r1",
                "kind": "unusable",
                "raw": "Day:",
                "locations": [loc("Day:")],
            },
            {
                "field_id": "score",
                "doc_id": "r1",
                "kind": "unusable",
                "raw": "Score:",
                "locations": [loc("Score:")],
            },
        ],
        field_answers=[
            {"field_id": "score", "status": "unusable", "values": []},
            {"field_id": "day", "status": "unusable", "values": []},
            {"field_id": "signs", "status": "not_found", "values": []},
        ],
    )
    values = [
        {"field_id": "day", "doc_id": "r1", "status": "unusable", "evidence": _ev("Day: 05/08")},
        {"field_id": "score", "doc_id": "r1", "status": "not_found"},
        {
            "field_id": "signs",
            "doc_id": "r1",
            "status": "unusable",
            "evidence": _ev("Denies fever."),
        },
    ]
    fields = [
        {"field_id": "score", "status": "not_found"},
        {"field_id": "day", "status": "unusable", "evidence": [_ev("Day: 05/08")]},
        {"field_id": "signs", "status": "not_found"},
    ]
    units = {u.field_id: u for u in score_case(key, _run(values, fields), FS)}
    # no value gold and no value predicted: value counts untouched
    assert all((u.tp, u.fp, u.fn) == (0, 0, 0) for u in units.values())
    assert units["day"].unusable_quote_ok and units["day"].categories == []
    assert units["score"].categories == ["unusable_missed"]
    assert units["signs"].categories == ["unusable_spurious"]
    det = _agg(list(units.values()))["unusable_detection"]
    assert (det["tp"], det["fp"], det["fn"], det["quote_correct_share"]) == (1, 1, 1, 1.0)
    lvl = case_level(key, _run(values, fields), needed=set())
    assert lvl["unusable_detected"] == [("score", False), ("day", True)]
    assert lvl["not_found_correct"] == [("signs", True)]
    assert [ok for _, ok in lvl["field_correct"]] == [False, True, True]


def test_evaluate_end_to_end_on_a_two_case_run(tmp_path, cpap_v12_dir, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The file-level scorer: loads keys and outputs, aggregates, bootstraps, writes categories.
    Case c1 is fully right; case c2 misses the score, so headline P/R/F1 are known by hand."""
    import json
    import shutil

    import yaml

    from priorauth.config import load_settings
    from priorauth_evals import field_eval

    pack = tmp_path / "packs" / "p"
    (pack / "extraction").mkdir(parents=True)
    (pack / "dataset" / "answer_keys").mkdir(parents=True)
    shutil.copy(cpap_v12_dir / "checklist.json", pack / "checklist.json")
    (pack / "extraction" / "fields.yaml").write_text(yaml.safe_dump(FS.model_dump(mode="json")))
    (pack / "dataset" / "dataset-manifest.json").write_text(
        json.dumps({"dataset_version": "t-ds", "answer_keys_sha256": "x"})
    )
    all_met = [
        {
            "criterion_id": f"CPAP-0{i}",
            "expected": "met",
            "planting": "planted",
            "spans": [{"doc_id": "r1", "start": 0, "end": 1}],
        }
        for i in range(8)
    ]
    found = [
        {"field_id": "score", "doc_id": "r1", "status": "found", "raw": "42 u", "value": 42.0,
         "evidence": _ev("Score: 42 u")},
        {"field_id": "day", "doc_id": "r1", "status": "found", "raw": "05/08/2026",
         "value": "2026-05-08", "evidence": _ev("05/08/2026")},
        {"field_id": "signs", "doc_id": "r1", "status": "found", "raw": "fever", "value": "fever",
         "assertion": "negated", "evidence": _ev("Denies fever.")},
    ]  # fmt: skip
    merged = [
        {"field_id": "score", "status": "found", "values": [42.0]},
        {"field_id": "day", "status": "found", "values": ["2026-05-08"]},
        {"field_id": "signs", "status": "found", "values": ["fever|negated"]},
    ]
    missed = {"field_id": "score", "doc_id": "r1", "status": "not_found"}
    runs = {
        "c1": _run(found, merged),
        "c2": _run(
            [missed, *found[1:]], [{"field_id": "score", "status": "not_found"}, *merged[1:]]
        ),
    }
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    for cid, run in runs.items():
        key = _key(case_id=cid, criteria=all_met)
        (pack / "dataset" / "answer_keys" / f"{cid}.json").write_text(key.model_dump_json())
        (run_dir / f"{cid}.json").write_text(
            run.model_copy(update={"case_id": cid}).model_dump_json()
        )
    meta = {"run_id": "r", "pack": "p", "dataset_version": "t-ds", "split": "dev",
            "cases": ["c1", "c2"], "model": "m"}  # fmt: skip
    (run_dir / "run.json").write_text(json.dumps(meta))
    settings = load_settings()
    local = settings.model_copy(
        update={"packs": settings.packs.model_copy(update={"root": str(tmp_path / "packs")})}
    )
    monkeypatch.setattr(field_eval, "load_settings", lambda: local)

    report = field_eval.evaluate(run_dir, "sys")

    h = report["headline"]
    assert (h["tp"], h["fp"], h["fn"]) == (5, 0, 1)
    assert (h["precision"], h["recall"], h["f1"]) == (1.0, 0.8333, 0.9091)
    assert h["case_field_correct"] == {"n": 6, "rate": 0.8333}
    assert report["error_categories"] == {"missed_not_reported": 1}
    assert report["by_field"]["score"]["recall"] == 0.5
    # two cases: every resample is {c1,c1} (F1 1.0), {c2,c2} (0.8) or mixed (0.9091)
    lo, hi = report["ci95"]["f1"]
    assert {lo, hi} <= {0.8, 0.9091, 1.0} and lo <= 0.9091 <= hi
    assert report["run"]["dataset_version"] == "t-ds" and report["run"]["cases"] == 2
