"""Scope names are matched after normalization, against a reviewed synonym list only."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.extraction.scope import LUMBAR_ESI, Scope, load_scope, normalize_name
from app.extraction.validators import validate_evidence


@pytest.mark.parametrize(
    ("raw", "normal"),
    [
        ("Lumbar Radiculopathy", "lumbar radiculopathy"),
        ("  LUMBAR   radiculopathy. ", "lumbar radiculopathy"),
        ("L-ESI", "l esi"),
        ("lumbar_epidural-steroid  injection", "lumbar epidural steroid injection"),
    ],
)
def test_normalize_name(raw: str, normal: str) -> None:
    assert normalize_name(raw) == normal


@pytest.mark.parametrize(
    "name",
    [
        "Lumbar Radiculopathy",
        "lumbar radiculopathy.",
        "Lumbar radic",
        "L5 radiculopathy",
        "L4 Radiculopathy",
        "Lumbosacral radiculopathy",
    ],
)
def test_diagnosis_synonyms_match(name: str) -> None:
    assert LUMBAR_ESI.matches_diagnosis(name)


@pytest.mark.parametrize(
    "name",
    ["Lumbar Epidural Steroid Injection", "LESI", "L-ESI", "l esi", "Lumbar ESI", "lumbar-esi"],
)
def test_treatment_synonyms_match(name: str) -> None:
    assert LUMBAR_ESI.matches_treatment(name)


@pytest.mark.parametrize(
    "name",
    [
        "Cervical Radiculopathy",
        "Radiculopathy",
        "Lumbar Spinal Stenosis",
        "S1 radiculopathy",  # not in the reviewed list
        "Lumbar Radiculopathy, left",  # longer names are not matched
    ],
)
def test_other_diagnoses_do_not_match(name: str) -> None:
    assert not LUMBAR_ESI.matches_diagnosis(name)


@pytest.mark.parametrize(
    "name",
    [
        "Knee Injection",
        "ESI",  # ambiguous: could be cervical
        "Cervical ESI",
        "Cervical Epidural Steroid Injection",
        "Lumbar Spinal Fusion",
        "Lumbar Epidural",
    ],
)
def test_other_treatments_do_not_match(name: str) -> None:
    assert not LUMBAR_ESI.matches_treatment(name)


def test_scope_file_is_read(tmp_path: Path) -> None:
    f = tmp_path / "s.toml"
    f.write_text('[x]\ndiagnosis = "A"\ntreatment = "B"\ntreatment_synonyms = ["b-1"]\n')
    scope = load_scope("x", f)
    assert scope == Scope(diagnosis="A", treatment="B", treatment_synonyms=("b-1",))
    assert scope.matches_treatment("B 1") and not scope.matches_diagnosis("B")


def _evidence(diagnosis: str, treatment: str) -> tuple[dict[str, object], str]:
    source = f"Assessment: {diagnosis}.\nPlan: {treatment}.\n"
    empty = {"value": None, "quote": ""}
    raw: dict[str, object] = {
        "scopeMatch": empty,
        "diagnosis": {"value": diagnosis, "quote": f"Assessment: {diagnosis}."},
        "treatment": {"value": treatment, "quote": f"Plan: {treatment}."},
        **{
            k: empty
            for k in (
                "imagingAvailable",
                "medicationTrial",
                "specialistEvaluation",
                "functionalLimitation",
                "conservativeTreatmentFailed",
                "physicalTherapyWeeks",
                "symptomsDurationMonths",
            )
        },
        "warnings": [],
    }
    return raw, source


@pytest.mark.parametrize(
    ("diagnosis", "treatment", "expected"),
    [
        ("L5 radiculopathy", "LESI", True),
        ("lumbar radic", "L-ESI", True),
        ("Cervical Radiculopathy", "LESI", False),
        ("L5 radiculopathy", "Knee Injection", False),
        ("L5 radiculopathy", "ESI", False),
    ],
)
def test_validator_uses_the_synonyms(diagnosis: str, treatment: str, expected: bool) -> None:
    raw, source = _evidence(diagnosis, treatment)
    result = validate_evidence(raw, source, LUMBAR_ESI)
    assert result.evidence.scopeMatch.value is expected
