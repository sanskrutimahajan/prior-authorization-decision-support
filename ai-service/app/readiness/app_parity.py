"""The Power Apps readiness logic, ported as is.

Source: the "Save and check requirements" button and the readiness label in
`power-apps/canvas/scrCaseDetails.pa.yaml`. The app keeps the Active Requirements rows whose
Payer, Treatment and Diagnosis equal the case's, marks each Met or Missing by its Requirement
Name, and shows "X of Y met  •  Z% readiness". It reads only Requirement Name, Minimum Duration
and Active: not Is Required, Rule Type, Duration Unit or Any Of Group. A name the formula does
not know is Missing. Approval needs a nonempty analysis with every requirement Met (the
reviewer's reason is checked on the decision screen, not here).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Literal

DEMO_REQUIREMENTS = Path(__file__).resolve().parents[3] / "data" / "demo-requirements.csv"
NO_MATCH = "No active requirements match this payer, treatment and diagnosis."

Result = Literal["Met", "Missing"]


@dataclass(frozen=True)
class Rule:
    name: str
    payer: str
    treatment: str
    diagnosis: str
    minimum_duration: int | None
    active: bool


@dataclass(frozen=True)
class CaseRecord:
    """The case columns the formula reads."""

    payer: str
    treatment: str
    diagnosis: str
    imaging_available: bool = False
    medication_trial: bool = False
    specialist_evaluation: bool = False
    functional_limitation: bool = False
    conservative_treatment_failed: bool = False
    physical_therapy_weeks: float | None = None
    symptoms_duration_months: float | None = None


@dataclass(frozen=True)
class AppReadiness:
    results: list[tuple[str, Result]]
    met: int
    total: int
    percent: int | None
    text: str
    can_approve: bool


def _at_least(value: float | None, minimum: int | None) -> bool:
    # Power Fx: !IsBlank(value) && value >= rule.'Minimum Duration'; a blank minimum compares as 0
    return value is not None and value >= (minimum or 0)


def rule_met(rule: Rule, case: CaseRecord) -> bool:
    checks = {
        "Confirmed Diagnosis": bool(case.diagnosis.strip()),
        "Imaging Available": case.imaging_available,
        "Physical Therapy": _at_least(case.physical_therapy_weeks, rule.minimum_duration),
        "Medication Trial": case.medication_trial,
        "Specialist Evaluation": case.specialist_evaluation,
        "Symptoms Duration": _at_least(case.symptoms_duration_months, rule.minimum_duration),
        "Functional Limitation": case.functional_limitation,
        "Conservative Treatment Failed": case.conservative_treatment_failed,
    }
    return checks.get(rule.name, False)


def _percent(met: int, total: int) -> int:
    # Text(n, "0") rounds half away from zero: 7 of 8 is 87.5, shown as 88
    return int((Decimal(100 * met) / Decimal(total)).quantize(Decimal(1), ROUND_HALF_UP))


def evaluate(rules: list[Rule], case: CaseRecord) -> AppReadiness:
    matched = [
        r
        for r in rules
        if r.payer == case.payer
        and r.treatment == case.treatment
        and r.diagnosis == case.diagnosis
        and r.active
    ]
    results: list[tuple[str, Result]] = [
        (r.name, "Met" if rule_met(r, case) else "Missing") for r in matched
    ]
    met, total = sum(res == "Met" for _, res in results), len(results)
    if not total:
        return AppReadiness(results, 0, 0, None, NO_MATCH, False)
    percent = _percent(met, total)
    text = f"{met} of {total} met  \u2022  {percent}% readiness"
    return AppReadiness(results, met, total, percent, text, met == total)


def load_rules(path: Path = DEMO_REQUIREMENTS) -> list[Rule]:
    with path.open(newline="", encoding="utf-8") as f:
        return [
            Rule(
                name=row["Requirement Name"],
                payer=row["Payer"],
                treatment=row["Treatment"],
                diagnosis=row["Diagnosis"],
                minimum_duration=int(row["Minimum Duration"]) if row["Minimum Duration"] else None,
                active=row["Active"].strip().lower() == "true",
            )
            for row in csv.DictReader(f)
        ]
