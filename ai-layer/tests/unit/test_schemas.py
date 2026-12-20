from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from priorauth.llm.base import cache_key
from priorauth.schemas.answer_key import CriterionKey, PlantedSpan
from priorauth.schemas.evidence import CriterionVerdict, EvidenceSpan
from priorauth.schemas.policy import Checklist, PolicySource

TRACE_EXAMPLE: dict[str, Any] = {
    "run_id": "2026-11-20T10:14Z_a3f9",
    "case_id": "cpap_017",
    "criterion_id": "CPAP-05",
    "checklist_version": "cpap-v1.1",
    "policy_ref": {"doc": "NCD 240.4", "section": "B.5.b"},
    "verdict": "met",
    "evidence": [
        {"doc_id": "sleep_report_017", "start": 812, "end": 832, "quote": "AHI 11.2 events/hour"},
        {"doc_id": "problem_list_017", "start": 45, "end": 67, "quote": "Essential hypertension"},
    ],
    "grounding_check": "pass",
    "model": "qwen2.5:7b@sha256:abc",
    "prompt_version": "extract-v3",
}


def test_trace_example_round_trips() -> None:
    v = CriterionVerdict.model_validate(TRACE_EXAMPLE)
    assert CriterionVerdict.model_validate_json(v.model_dump_json()) == v


def test_span_length_must_match_quote() -> None:
    with pytest.raises(ValidationError, match="len"):
        EvidenceSpan(doc_id="d", start=0, end=5, quote="abc")


def test_met_requires_evidence() -> None:
    with pytest.raises(ValidationError, match="at least one evidence"):
        CriterionVerdict.model_validate(TRACE_EXAMPLE | {"evidence": []})


def test_unknown_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        CriterionVerdict.model_validate(TRACE_EXAMPLE | {"approved": True})


def test_confirmed_source_needs_sentence() -> None:
    with pytest.raises(ValidationError, match="needs its sentence"):
        PolicySource(doc="NCD 240.4", section="B.1", sentence=None, status="confirmed")


@pytest.mark.parametrize(
    ("kwargs", "msg"),
    [
        ({"planting": "absent", "expected": "met"}, "must be expected 'missing'"),
        (
            {
                "planting": "absent",
                "expected": "missing",
                "spans": [{"doc_id": "d", "start": 0, "end": 2}],
            },
            "cannot have spans",
        ),
        ({"planting": "planted", "expected": "met"}, "needs at least one span"),
        (
            {
                "planting": "ambiguous",
                "expected": "met",
                "spans": [{"doc_id": "d", "start": 0, "end": 2}],
            },
            "expected 'unclear'",
        ),
    ],
)
def test_answer_key_consistency(kwargs: dict[str, Any], msg: str) -> None:
    with pytest.raises(ValidationError, match=msg):
        CriterionKey.model_validate({"criterion_id": "CPAP-04"} | kwargs)


def test_planted_span_ordering() -> None:
    with pytest.raises(ValidationError):
        PlantedSpan(doc_id="d", start=5, end=5)


def _checklist_dict(cpap_checklist: Checklist) -> dict[str, Any]:
    return cpap_checklist.model_dump(mode="json")


def test_checklist_rejects_logic_drift(cpap_checklist: Checklist) -> None:
    d = _checklist_dict(cpap_checklist)
    d["case_logic"]["args"].append("CPAP-99")
    with pytest.raises(ValidationError, match="unknown criteria"):
        Checklist.model_validate(d)
    d = _checklist_dict(cpap_checklist)
    d["case_logic"]["args"].remove("CPAP-07")
    with pytest.raises(ValidationError, match="missing from case_logic"):
        Checklist.model_validate(d)
    d = _checklist_dict(cpap_checklist)
    d["case_logic"]["args"].append("CPAP-00")
    with pytest.raises(ValidationError, match="more than once"):
        Checklist.model_validate(d)
    d = _checklist_dict(cpap_checklist)
    d["criteria"].append(d["criteria"][0])
    with pytest.raises(ValidationError, match="duplicate"):
        Checklist.model_validate(d)
    d = _checklist_dict(cpap_checklist)
    d["criteria"][0]["sources"][0]["doc"] = "LCD L99999"
    with pytest.raises(ValidationError, match="undeclared"):
        Checklist.model_validate(d)


def test_checklist_lookup(cpap_checklist: Checklist) -> None:
    assert cpap_checklist.criterion("CPAP-04").params["min_index"] == 15
    with pytest.raises(KeyError):
        cpap_checklist.criterion("CPAP-99")


def test_cache_key_is_order_independent_and_sensitive() -> None:
    a = cache_key("sha256:x", "extract-v1", {"a": 1, "b": [1, 2]})
    assert a == cache_key("sha256:x", "extract-v1", {"b": [1, 2], "a": 1})
    assert a != cache_key("sha256:x", "extract-v2", {"a": 1, "b": [1, 2]})
    assert a != cache_key("sha256:y", "extract-v1", {"a": 1, "b": [1, 2]})
    assert a != cache_key("sha256:x", "extract-v1", {"a": 2, "b": [1, 2]})


def test_valid_planted_key_and_case_key_rules() -> None:
    from priorauth.schemas.answer_key import CaseKey

    span = {"doc_id": "sleep_report_001", "start": 10, "end": 30}
    planted = {"criterion_id": "CPAP-04", "expected": "met", "planting": "planted", "spans": [span]}
    absent = {"criterion_id": "CPAP-05", "expected": "missing", "planting": "absent"}
    base = {
        "case_id": "cpap_001",
        "checklist_version": "cpap-v1.1",
        "generator_version": "gen-0.1",
        "seed": 7,
        "expected_result": "documentation_complete",
    }
    key = CaseKey.model_validate(base | {"criteria": [planted, absent]})
    assert key.criteria[0].spans[0].end == 30
    with pytest.raises(ValidationError, match="duplicate"):
        CaseKey.model_validate(base | {"criteria": [planted, planted]})


def test_run_metadata_round_trip() -> None:
    import datetime as dt

    from priorauth.schemas.run import RunMetadata

    meta = RunMetadata(
        run_id="2026-11-20T10:14Z_a3f9",
        started_at=dt.datetime(2026, 11, 20, 10, 14, tzinfo=dt.UTC),
        git_commit="4f05b2e",
        model_name="qwen2.5:7b-instruct",
        model_digest="sha256:845dbda0ea48",
        prompt_version="extract-v1",
        temperature=0.0,
        seed=42,
        checklist_version="cpap-v1.1",
        dataset_version="cpap-ds-0.1",
    )
    assert RunMetadata.model_validate_json(meta.model_dump_json()) == meta
