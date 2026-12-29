"""Readiness from a policy's criteria and a case's validated evidence.

Each criterion is Met, Missing or Unclear:
- A boolean criterion is Met when its evidence value is true; false or null is Missing.
- A min_number criterion is Met when the value is at least the threshold, both in the evidence
  field's own unit (weeks for physicalTherapyWeeks, months for symptomsDurationMonths). Units are
  never converted: a criterion in another unit is Unclear.
- A rejected or invalid value never counts as Met (PLAN.md, adapted from ai-layer ADR-028): a value
  the validators removed, or a field carrying CONFLICT, UNIT_MISMATCH, RANGE_STATED or
  MENTIONED_NO_VALUE, is Unclear; a plain null is Missing.
- Knee MRI evidence (`KneeEvidenceExtraction`) states knee pain duration in two fields, weeks and
  months. A kneePainDuration criterion reads the field in its own unit (kneePainWeeks for a
  criterion in weeks, kneePainMonths for one in months), so it is never converted either. When
  that field is null but the other unit's field has a value, the criterion is Unclear (stated in
  another unit), not Missing.
- A criterion with no evidence field in the case's schema is Unclear.

Criteria in the same any_of_group combine with OR (Met if any member is Met, else Unclear if any
is Unclear, else Missing); everything else combines with AND. A group counts as one item in the
percentage. A criterion's qualifier ("prescription", "within the last 6 months") is passed to the
reviewer, not checked: the evidence has no field for it.

Known gaps are rules the criteria cannot express (`policies/criteria.json`). The evidence cannot
show whether one applies (for example, red-flag symptoms), so a policy with any known gap is never
"ready": its status is "reviewer_check" with the gap listed.

    uv run python -m app.readiness.engine --doc-id demo-payer-c_lesi_v1 --evidence case.json
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.policy_rag.corpus import POLICIES, load_json
from app.schemas.evidence import AnyValidated, KneeValidatedEvidence, ValidatedEvidence

Status = Literal["Met", "Missing", "Unclear"]
REVIEWER_CHECK = "policy has unmodelled exceptions; reviewer check"

BOOLEAN_FIELDS = {
    "imagingAvailable",
    "medicationTrial",
    "specialistEvaluation",
    "functionalLimitation",
    "conservativeTreatmentFailed",
    "kneeXrayCompleted",
    "internalDerangementExamFinding",
    "mechanicalSymptoms",
}
NUMBER_FIELDS = {
    "physicalTherapyWeeks": "weeks",
    "symptomsDurationMonths": "months",
    "kneePainWeeks": "weeks",
    "kneePainMonths": "months",
}
# a criterion whose evidence field depends on the criterion's unit
BY_UNIT = {"kneePainDuration": {"weeks": "kneePainWeeks", "months": "kneePainMonths"}}
UNCLEAR_WARNINGS = {"CONFLICT", "UNIT_MISMATCH", "RANGE_STATED", "MENTIONED_NO_VALUE"}
# validation issues that mean a value was given and then removed
REMOVED_VALUE = {
    "value_without_quote",
    "quote_not_in_source",
    "quote_is_instruction",
    "value_not_in_quote",
    "number_not_supported_by_quote",
    "value_from_range",
    "value_removed_by_conflict",
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class RuleCriterion(_Strict):
    """A criterion as labelled in criteria.json or extracted by app.policy_rag.criteria."""

    name: str
    type: Literal["boolean", "min_number"]
    threshold: float | None = None
    unit: str | None = None
    any_of_group: str | None = None
    qualifier: str | None = None


class KnownGap(_Strict):
    id: str
    description: str
    quote: str


class CriterionResult(_Strict):
    name: str
    status: Status
    reason: str
    value: bool | float | None
    quote: str
    qualifier: str | None
    any_of_group: str | None


class ItemResult(_Strict):
    label: str  # the criterion name, or "any of: a, b" for a group
    status: Status
    members: list[str]


class Readiness(_Strict):
    status: Literal["ready", "not_ready", "reviewer_check"]
    met: int
    total: int
    percent: int | None
    items: list[ItemResult]
    criteria: list[CriterionResult]
    reviewer_checks: list[str]


def evidence_field(c: RuleCriterion) -> str:
    """The evidence field a criterion reads (its own name unless it depends on the unit)."""
    return BY_UNIT.get(c.name, {}).get(c.unit or "", c.name)


def criterion_status(c: RuleCriterion, validated: AnyValidated) -> CriterionResult:
    def result(status: Status, reason: str, value: Any = None, quote: str = "") -> CriterionResult:
        return CriterionResult(
            name=c.name,
            status=status,
            reason=reason,
            value=value,
            quote=quote,
            qualifier=c.qualifier,
            any_of_group=c.any_of_group,
        )

    field = evidence_field(c)
    known = field in BOOLEAN_FIELDS or field in NUMBER_FIELDS
    if not known or field not in type(validated.evidence).model_fields:
        return result("Unclear", "no evidence field for this criterion")
    ev = getattr(validated.evidence, field)
    warnings = {w.code for w in validated.evidence.warnings if w.field == field}
    if warnings & UNCLEAR_WARNINGS:
        return result("Unclear", "evidence warning: " + ", ".join(sorted(warnings)))
    removed = sorted({i.code for i in validated.issues if i.field == field} & REMOVED_VALUE)
    if removed:
        return result("Unclear", "value removed by validation: " + ", ".join(removed))
    if ev.value is None:
        for unit, other in BY_UNIT.get(c.name, {}).items():
            stated = getattr(validated.evidence, other, None)
            if other != field and stated is not None and stated.value is not None:
                return result("Unclear", f"stated in {unit}, criterion in {c.unit}; not converted")
        return result("Missing", "not stated")
    if c.type == "boolean":
        status: Status = "Met" if ev.value is True else "Missing"
        return result(status, "stated" if ev.value else "stated as not done", ev.value, ev.quote)
    if field not in NUMBER_FIELDS or c.threshold is None:
        return result("Unclear", "a minimum needs a number field and a threshold")
    if c.unit != NUMBER_FIELDS[field]:
        return result("Unclear", f"criterion is in {c.unit}, evidence in {NUMBER_FIELDS[field]}")
    met = ev.value >= c.threshold
    reason = f"{ev.value:g} {c.unit} {'>=' if met else '<'} {c.threshold:g}"
    return result("Met" if met else "Missing", reason, ev.value, ev.quote)


def _combine(statuses: Iterable[Status]) -> Status:
    s = set(statuses)
    return "Met" if "Met" in s else "Unclear" if "Unclear" in s else "Missing"


def evaluate(
    criteria: list[RuleCriterion],
    validated: AnyValidated,
    known_gaps: list[KnownGap] | None = None,
) -> Readiness:
    results = [criterion_status(c, validated) for c in criteria]
    items: list[ItemResult] = []
    groups: dict[str, list[CriterionResult]] = {}
    for r in results:
        if r.any_of_group is None:
            items.append(ItemResult(label=r.name, status=r.status, members=[r.name]))
        elif r.any_of_group not in groups:
            groups[r.any_of_group] = [r]
            items.append(ItemResult(label=r.any_of_group, status="Missing", members=[]))
        else:
            groups[r.any_of_group].append(r)
    for i, item in enumerate(items):
        if item.label in groups and not item.members:
            members = groups[item.label]
            items[i] = ItemResult(
                label="any of: " + ", ".join(m.name for m in members),
                status=_combine(m.status for m in members),
                members=[m.name for m in members],
            )
    met, total = sum(i.status == "Met" for i in items), len(items)
    checks = [f"{REVIEWER_CHECK}: {g.id} {g.description}" for g in known_gaps or []]
    ready = total > 0 and met == total
    status: Literal["ready", "not_ready", "reviewer_check"] = (
        "reviewer_check" if checks else "ready" if ready else "not_ready"
    )
    percent = round(100 * met / total) if total else None
    return Readiness(
        status=status,
        met=met,
        total=total,
        percent=percent,
        items=items,
        criteria=results,
        reviewer_checks=checks,
    )


def labelled_policy(
    doc_id: str, root: Path = POLICIES
) -> tuple[list[RuleCriterion], list[KnownGap]]:
    """The owner-reviewed criteria and known gaps of one policy from criteria.json."""
    labels: Mapping[str, Any] = load_json(root / "criteria.json")
    criteria = [RuleCriterion.model_validate(c) for c in labels["criteria"][doc_id]]
    gaps = [KnownGap.model_validate(g) for g in labels.get("known_gaps", {}).get(doc_id, [])]
    return criteria, gaps


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Readiness of one case against one policy.")
    parser.add_argument("--doc-id", required=True, help="policy doc id in policies/criteria.json")
    parser.add_argument("--evidence", type=Path, required=True, help="ValidatedEvidence JSON")
    args = parser.parse_args(argv)
    criteria, gaps = labelled_policy(args.doc_id)
    text = args.evidence.read_text()
    validated: AnyValidated
    if "knee" in args.doc_id:
        validated = KneeValidatedEvidence.model_validate_json(text)
    else:
        validated = ValidatedEvidence.model_validate_json(text)
    print(evaluate(criteria, validated, gaps).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
