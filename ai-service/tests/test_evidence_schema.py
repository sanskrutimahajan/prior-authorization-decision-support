"""EvidenceExtraction matches the shape and types ai-builder/prompt.txt asks for."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas.evidence import EVIDENCE_FIELDS, EvidenceExtraction

RECORDED = sorted((Path(__file__).parents[2] / "ai-builder" / "evaluation").glob("*.actual.json"))


def _load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def test_the_recorded_outputs_are_found() -> None:
    assert [p.name for p in RECORDED] == [
        "complete.actual.json",
        "conflict.actual.json",
        "missing-negated.actual.json",
        "missing-negated.revised.actual.json",
    ]


WELL_FORMED = [p for p in RECORDED if p.name != "conflict.actual.json"]


def test_free_text_warnings_from_ai_builder_are_rejected() -> None:
    # conflict.actual.json has free-text warnings (and a null scopeMatch); warnings are codes now
    data = _load(RECORDED[1])
    assert isinstance(data["warnings"][0], str)
    with pytest.raises(ValidationError, match="warnings"):
        EvidenceExtraction.model_validate(data | {"scopeMatch": {"value": True, "quote": "x"}})


@pytest.mark.parametrize("path", WELL_FORMED, ids=lambda p: p.name)
def test_recorded_model_outputs_parse(path: Path) -> None:
    out = EvidenceExtraction.model_validate(_load(path))
    assert out.model_dump(mode="json") == _load(path)


def test_recorded_conflict_output_breaks_the_shape() -> None:
    # Known bug 1 (PLAN.md section 1): the model returned "scopeMatch": null instead of an object
    # with value and quote. Replayed without its free-text warnings (tests/recorded.py), the schema
    # rejects exactly that and nothing else.
    with pytest.raises(ValidationError) as err:
        EvidenceExtraction.model_validate(_load(RECORDED[1]) | {"warnings": []})
    assert [e["loc"] for e in err.value.errors()] == [("scopeMatch",)]


def test_keys_follow_the_prompt() -> None:
    assert EVIDENCE_FIELDS == (
        "scopeMatch",
        "diagnosis",
        "treatment",
        "imagingAvailable",
        "medicationTrial",
        "specialistEvaluation",
        "functionalLimitation",
        "conservativeTreatmentFailed",
        "physicalTherapyWeeks",
        "symptomsDurationMonths",
    )


def _complete() -> dict[str, Any]:
    return _load(RECORDED[0])


def _with(path: tuple[str, ...], value: Any) -> dict[str, Any]:
    data = copy.deepcopy(_complete())
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return data


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("imagingAvailable", "value"), "true"),  # a string is not a flag
        (("scopeMatch", "value"), 1),
        (("physicalTherapyWeeks", "value"), "6"),  # a string is not a number
        (("physicalTherapyWeeks", "value"), True),
        (("symptomsDurationMonths", "value"), -1),  # nonnegative only
        (("diagnosis", "value"), 3),
        (("diagnosis", "quote"), None),  # unknown means an empty string, not null
        (("warnings",), "one warning"),
    ],
)
def test_wrong_types_are_rejected(path: tuple[str, ...], value: Any) -> None:
    with pytest.raises(ValidationError):
        EvidenceExtraction.model_validate(_with(path, value))


def test_missing_and_extra_keys_are_rejected() -> None:
    missing = _complete()
    del missing["treatment"]
    extra = _complete() | {"approved": {"value": True, "quote": ""}}
    nested_extra = _with(("imagingAvailable", "page"), 2)
    for data in (missing, extra, nested_extra):
        with pytest.raises(ValidationError):
            EvidenceExtraction.model_validate(data)


def test_json_schema_suits_structured_output() -> None:
    # Strict structured-output modes need every object closed and every key required.
    schema = EvidenceExtraction.model_json_schema()
    objects = [schema, *schema["$defs"].values()]
    for obj in objects:
        assert obj["additionalProperties"] is False
        assert sorted(obj["required"]) == sorted(obj["properties"])
