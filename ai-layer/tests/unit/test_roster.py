from __future__ import annotations

from typing import Any

from priorauth_datagen.roster import patient_from_bundle


def _cond(text: str, status: str = "active") -> dict[str, Any]:
    return {
        "resource": {
            "resourceType": "Condition",
            "clinicalStatus": {"coding": [{"code": status}]},
            "code": {"text": text},
        }
    }


def _bundle(*conditions: dict[str, Any], deceased: bool = False) -> dict[str, Any]:
    patient: dict[str, Any] = {
        "resourceType": "Patient",
        "id": "abc",
        "gender": "male",
        "birthDate": "1970-01-01",
        "name": [{"given": ["Jon123"], "family": "Doe456"}],
    }
    if deceased:
        patient["deceasedDateTime"] = "2020-01-01"
    return {"entry": [{"resource": patient}, *conditions]}


def test_confounders_acute_findings_and_resolved_are_dropped() -> None:
    p = patient_from_bundle(
        _bundle(
            _cond("Essential hypertension (disorder)"),
            _cond("Major depressive disorder (disorder)"),
            _cond("Sleep apnea (disorder)"),
            _cond("Ischemic heart disease (disorder)"),
            _cond("Acute bronchitis (disorder)"),
            _cond("Stress (finding)"),
            _cond("Asthma (disorder)", status="resolved"),
            _cond("Hyperlipidemia (disorder)"),
            _cond("Hyperlipidemia (disorder)"),
        ),
        "b.json",
    )
    assert p is not None
    assert (p.given, p.family) == ("Jon", "Doe")
    assert p.background_conditions == ["Hyperlipidemia"]


def test_deceased_or_missing_patient_is_skipped() -> None:
    assert patient_from_bundle(_bundle(deceased=True), "b.json") is None
    assert patient_from_bundle({"entry": [_cond("Asthma (disorder)")]}, "b.json") is None
