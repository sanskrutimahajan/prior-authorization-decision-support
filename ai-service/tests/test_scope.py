"""Scope names are matched in canonical form, against a reviewed synonym list only."""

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


# (name, matches): every rule is tested in both directions
DIAGNOSIS_CASES: list[tuple[str, bool]] = [
    ("Lumbar Radiculopathy", True),
    ("lumbar radiculopathy.", True),
    ("Lumbar radic", True),
    ("L5 radiculopathy", True),  # lumbar level, no region word -> lumbar
    ("L4 Radiculopathy", True),
    ("Right L5 radiculopathy", True),
    ("Left L4-L5 lumbar radiculopathy", True),
    ("Bilateral L5-S1 radiculopathy", True),
    ("Lumbar radiculopathy (M54.16)", True),
    ("Right L5 radiculopathy (M54.16)", True),
    ("Lumbar Radiculopathy, left", True),
    ("Cervical Radiculopathy", False),
    ("Right C6 radiculopathy (M54.12)", False),
    ("Thoracic radiculopathy", False),
    ("Left T10 thoracic radiculopathy", False),
    ("L5 cervical radiculopathy", False),  # a region word wins over the level
    ("S1 radiculopathy", False),  # S1 alone is not a lumbar level
    ("Lumbosacral radiculopathy", False),  # policy_decisions: separate ICD-10 code
    ("Lumbosacral radiculopathy (M54.17)", False),
    ("Radiculopathy", False),
    ("Left radiculopathy", False),
    ("Lumbar Spinal Stenosis", False),
    ("L4-L5 lumbar spinal stenosis", False),
    # clinical qualifiers
    ("Chronic lumbar radiculopathy", True),
    ("Acute L5 radiculopathy", True),
    ("Lumbar radiculopathy, chronic", True),
    ("Lumbar radiculopathy secondary to L5-S1 disc herniation", True),
    ("Right L5 radiculopathy due to foraminal stenosis", True),
    ("Lumbar radiculopathy with neurogenic claudication", True),
    ("Chronic lumbar radiculopathy (M54.16) with left leg weakness", True),
    ("Suspected lumbar radiculopathy", False),
    ("Lumbar radiculopathy, ruled out", False),
    ("Lumbar radiculopathy ruled out", False),
    ("History of lumbar radiculopathy", False),
    ("No lumbar radiculopathy", False),
    ("Suspected lumbar radiculopathy secondary to disc herniation", False),
    ("Chronic cervical radiculopathy", False),
    ("Cervical radiculopathy with lumbar pain", False),
]
TREATMENT_CASES: list[tuple[str, bool]] = [
    ("Lumbar Epidural Steroid Injection", True),
    ("LESI", True),
    ("L-ESI", True),
    ("l esi", True),
    ("Lumbar ESI", True),
    ("lumbar-esi", True),
    ("Left L5 TFESI", True),
    ("Right L4-L5 TF-ESI", True),
    ("Bilateral L5-S1 ILESI", True),
    ("L5-S1 interlaminar epidural steroid injection", True),
    ("Right L4-L5 transforaminal epidural steroid injection", True),
    ("Lumbar interlaminar ESI", True),
    ("Left lumbar transforaminal ESI", True),
    ("ESI", False),  # ambiguous: could be cervical
    ("TFESI", False),  # no level or region: could be cervical
    ("Left TFESI", False),
    ("Caudal epidural steroid injection", False),  # no region given
    ("Cervical ESI", False),
    ("Cervical Epidural Steroid Injection", False),
    ("C5-C6 ILESI", False),
    ("Right C6-C7 transforaminal epidural steroid injection", False),
    ("Thoracic ESI", False),
    ("T11-T12 interlaminar epidural steroid injection", False),
    ("Knee Injection", False),
    ("Right knee steroid injection", False),
    ("Lumbar facet injection", False),
    ("L4-L5 facet joint injection", False),
    ("Lumbar Spinal Fusion", False),
    ("Lumbar Epidural", False),
    # procedural qualifiers
    ("Lumbar ESI under fluoroscopy", True),
    ("Left L5 TFESI with fluoroscopic guidance", True),
    ("Lumbar epidural steroid injection with imaging guidance", True),
    ("L5-S1 ILESI under fluoroscopic guidance", True),
    ("Cervical ESI under fluoroscopy", False),
    ("Lumbar facet injection with imaging guidance", False),
    ("ESI under fluoroscopy", False),
    # repeat injections: policy_decisions, not matched
    ("Repeat lumbar ESI", False),
    ("Repeat lumbar epidural steroid injection", False),
    ("Second L5 TFESI", False),
    ("Lumbar ESI #2", False),
    ("Repeat left L5 TFESI under fluoroscopy", False),
]


@pytest.mark.parametrize(("name", "matches"), DIAGNOSIS_CASES)
def test_diagnosis_matching(name: str, matches: bool) -> None:
    assert LUMBAR_ESI.matches_diagnosis(name) is matches


@pytest.mark.parametrize(("name", "matches"), TREATMENT_CASES)
def test_treatment_matching(name: str, matches: bool) -> None:
    assert LUMBAR_ESI.matches_treatment(name) is matches


@pytest.mark.parametrize(
    ("name", "treatment", "canonical"),
    [
        ("Left L5 TFESI", True, "lumbar esi"),
        ("Right L5 radiculopathy (M54.16)", False, "lumbar radiculopathy"),
        (
            "L5-S1 interlaminar epidural steroid injection",
            True,
            "lumbar epidural steroid injection",
        ),
        ("Left C6 radiculopathy", False, "c6 radiculopathy"),
        ("S1 radiculopathy", False, "radiculopathy"),
    ],
)
def test_canonical_form(name: str, treatment: bool, canonical: str) -> None:
    assert LUMBAR_ESI.canonical(name, treatment=treatment) == canonical


def test_policy_decisions_are_listed_but_not_matched() -> None:
    assert LUMBAR_ESI.policy_decisions == (
        "lumbosacral radiculopathy",
        "repeat lumbar epidural steroid injection",
    )
    diagnosis, treatment = LUMBAR_ESI.policy_decisions
    assert not LUMBAR_ESI.matches_diagnosis(diagnosis)
    assert not LUMBAR_ESI.matches_treatment(treatment)
    assert "lumbosacral radiculopathy" not in LUMBAR_ESI.diagnosis_synonyms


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
        ("Right L5 radiculopathy (M54.16)", "Left L5 TFESI", True),
        ("Lumbosacral radiculopathy", "LESI", False),
    ],
)
def test_validator_uses_the_synonyms(diagnosis: str, treatment: str, expected: bool) -> None:
    raw, source = _evidence(diagnosis, treatment)
    result = validate_evidence(raw, source, LUMBAR_ESI)
    assert result.evidence.scopeMatch.value is expected
