"""Readiness (PLAN.md Phase 2, Task 6): the app's logic ported as is, and the policy engine."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from app.readiness import app_parity as ap
from app.readiness.engine import (
    REVIEWER_CHECK,
    KnownGap,
    RuleCriterion,
    evaluate,
    labelled_policy,
)
from app.schemas.evidence import ValidatedEvidence

LUMBAR = ("Aetna", "Lumbar Epidural Steroid Injection", "Lumbar Radiculopathy")
FIVE_FLAGS: dict[str, Any] = {
    "imaging_available": True,
    "medication_trial": True,
    "specialist_evaluation": True,
    "functional_limitation": True,
    "conservative_treatment_failed": True,
}

# --- the app's logic ----------------------------------------------------------------------------


def _case(
    pt: float | None, months: float | None, flags: dict[str, Any] = FIVE_FLAGS
) -> ap.CaseRecord:
    return ap.CaseRecord(
        *LUMBAR, **flags, physical_therapy_weeks=pt, symptoms_duration_months=months
    )


@pytest.mark.parametrize(
    ("pt", "months", "met", "percent", "approve"),
    [
        (4, 2, 6, 75, False),  # README: 6/8 Met -> 75%
        (6, 2, 7, 88, False),  # end-to-end results: 88% (87.5 rounded half up, like Text(, "0"))
        (6, 3, 8, 100, True),  # README: 8/8 -> 100%
    ],
)
def test_readme_examples(pt: float, months: float, met: int, percent: int, approve: bool) -> None:
    out = ap.evaluate(ap.load_rules(), _case(pt, months))
    assert (out.met, out.total, out.percent, out.can_approve) == (met, 8, percent, approve)
    assert out.text == f"{met} of 8 met  \u2022  {percent}% readiness"


def test_every_demo_combination_and_no_match() -> None:
    rules = ap.load_rules()
    combos = {(r.payer, r.treatment, r.diagnosis) for r in rules}
    assert len(combos) == 6
    everything = dict.fromkeys(FIVE_FLAGS, True)
    for payer, treatment, diagnosis in combos:
        count = sum(
            (r.payer, r.treatment, r.diagnosis) == (payer, treatment, diagnosis) for r in rules
        )
        full = ap.CaseRecord(payer, treatment, diagnosis, **everything, physical_therapy_weeks=6,
                             symptoms_duration_months=3)  # fmt: skip
        assert (ap.evaluate(rules, full).met, ap.evaluate(rules, full).total) == (count, count)
        empty = ap.evaluate(rules, ap.CaseRecord(payer, treatment, diagnosis))
        assert empty.met == 1 and empty.total == count  # only Confirmed Diagnosis
        assert not empty.can_approve
    none = ap.evaluate(rules, ap.CaseRecord("Demo Payer A", *LUMBAR[1:]))
    assert none.total == 0 and none.text == ap.NO_MATCH and not none.can_approve


def test_app_quirks_are_kept() -> None:
    rule = ap.Rule("Physical Therapy", *LUMBAR, None, True)
    case = _case(0, None)
    assert ap.rule_met(rule, case)  # a blank minimum compares as 0
    assert not ap.rule_met(replace(rule, name="Knee X-ray Completed"), case)  # unknown name
    assert not ap.rule_met(replace(rule, name="Confirmed Diagnosis"), replace(case, diagnosis=" "))
    inactive = [replace(r, active=False) for r in ap.load_rules()]
    assert ap.evaluate(inactive, _case(6, 3)).total == 0  # Drafts never match


# --- the policy engine --------------------------------------------------------------------------


def _evidence(
    values: dict[str, Any],
    warnings: tuple[tuple[str, str], ...] = (),
    issues: tuple[tuple[str, str], ...] = (),
) -> ValidatedEvidence:
    def field(name: str) -> dict[str, Any]:
        v = values.get(name)
        return {"value": v, "quote": "" if v is None else f"note says {name}"}

    names = [
        "scopeMatch", "diagnosis", "treatment", "imagingAvailable", "medicationTrial",
        "specialistEvaluation", "functionalLimitation", "conservativeTreatmentFailed",
        "physicalTherapyWeeks", "symptomsDurationMonths",
    ]  # fmt: skip
    evidence: dict[str, Any] = {n: field(n) for n in names}
    evidence["warnings"] = [{"code": c, "field": f, "message": ""} for c, f in warnings]
    return ValidatedEvidence.model_validate(
        {
            "evidence": evidence,
            "issues": [{"code": c, "field": f, "detail": ""} for c, f in issues],
        }
    )


def _crit(name: str, kind: str = "boolean", **kw: Any) -> RuleCriterion:
    return RuleCriterion(name=name, type=kind, **kw)


PT6 = _crit("physicalTherapyWeeks", "min_number", threshold=6, unit="weeks")


def test_met_missing_and_thresholds() -> None:
    crits = [_crit("imagingAvailable"), _crit("medicationTrial"), PT6]
    out = evaluate(crits, _evidence({"imagingAvailable": True, "medicationTrial": False,
                                     "physicalTherapyWeeks": 6.0}))  # fmt: skip
    assert [c.status for c in out.criteria] == ["Met", "Missing", "Met"]
    assert (out.met, out.total, out.percent, out.status) == (2, 3, 67, "not_ready")
    low = evaluate([PT6], _evidence({"physicalTherapyWeeks": 5.0}))
    assert low.criteria[0].status == "Missing" and low.criteria[0].reason == "5 weeks < 6"
    assert evaluate([PT6], _evidence({"physicalTherapyWeeks": 8.0})).status == "ready"


@pytest.mark.parametrize(
    "code", ["CONFLICT", "UNIT_MISMATCH", "RANGE_STATED", "MENTIONED_NO_VALUE"]
)
def test_a_warning_is_never_met(code: str) -> None:
    out = evaluate([PT6], _evidence({"physicalTherapyWeeks": 8.0}, warnings=((code, PT6.name),)))
    assert out.criteria[0].status == "Unclear" and code in out.criteria[0].reason


def test_a_removed_value_is_never_met_and_null_is_missing() -> None:
    removed = evaluate([PT6], _evidence({}, issues=(("number_not_supported_by_quote", PT6.name),)))
    assert removed.criteria[0].status == "Unclear"
    assert evaluate([PT6], _evidence({})).criteria[0].status == "Missing"
    other = evaluate([PT6], _evidence({}, issues=(("quote_without_value", PT6.name),)))
    assert other.criteria[0].status == "Missing"  # a stray quote was removed, no value was given


def test_units_are_never_converted() -> None:
    weeks_of_symptoms = _crit("symptomsDurationMonths", "min_number", threshold=4, unit="weeks")
    out = evaluate([weeks_of_symptoms], _evidence({"symptomsDurationMonths": 12.0}))
    assert out.criteria[0].status == "Unclear" and "weeks" in out.criteria[0].reason


def test_a_criterion_outside_the_evidence_schema_is_unclear() -> None:
    # a knee criterion against lumbar evidence: the field is not in the schema
    out = evaluate([_crit("kneeXrayCompleted")], _evidence({"imagingAvailable": True}))
    assert out.criteria[0].status == "Unclear" and out.status == "not_ready"


def test_or_group_counts_as_one_item() -> None:
    pt = PT6.model_copy(update={"any_of_group": "4"})
    meds = _crit("medicationTrial", any_of_group="4", qualifier="prescription")
    crits = [_crit("imagingAvailable"), pt, meds]
    either = evaluate(crits, _evidence({"imagingAvailable": True, "medicationTrial": True}))
    assert (either.met, either.total, either.status) == (2, 2, "ready")
    assert either.items[1].label == "any of: physicalTherapyWeeks, medicationTrial"
    assert either.criteria[2].qualifier == "prescription"
    unclear = evaluate(crits, _evidence({"imagingAvailable": True},
                                        warnings=(("CONFLICT", "medicationTrial"),)))  # fmt: skip
    assert unclear.items[1].status == "Unclear"
    assert evaluate(crits, _evidence({"imagingAvailable": True})).items[1].status == "Missing"


def test_known_gap_always_needs_a_reviewer() -> None:
    gap = KnownGap(id="B3", description="Imaging only with red flags.", quote="q")
    out = evaluate([PT6], _evidence({"physicalTherapyWeeks": 6.0}), [gap])
    assert out.status == "reviewer_check" and out.met == out.total
    assert out.reviewer_checks == [f"{REVIEWER_CHECK}: B3 Imaging only with red flags."]


def test_labelled_policies_load() -> None:
    criteria, gaps = labelled_policy("demo-payer-b_lesi_v1")
    assert [g.id for g in gaps] == ["B3"] and len(criteria) == 4
    criteria, gaps = labelled_policy("demo-payer-c_lesi_v1")
    assert gaps == [] and {c.any_of_group for c in criteria} == {None, "4"}
