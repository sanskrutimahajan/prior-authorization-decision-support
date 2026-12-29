"""Evidence extracted from one case document, as `ai-builder/prompt.txt` asks the model for it.

Eleven keys, every key except `warnings` an object with `value` and `quote`. Types follow the
prompt's wording:
- diagnosis, treatment: "a string or null"
- scopeMatch and the five evidence flags: "true, false or null"
- physicalTherapyWeeks, symptomsDurationMonths: "a nonnegative number ... or null"; decimals
  such as 1.5 are allowed when the note states them, and are never rounded
- warnings: a list of `{code, field, message}` with a fixed set of codes (`WarningCode`), so they
  can be scored and acted on. `extract_v3` (the service default) and `extract_v2` describe the
  codes;
  `extract_v1` (the AI Builder prompt, kept unchanged for the AI Builder replay tests) still
  describes warnings as strings. Structured output sends this schema with either prompt, so the
  answer always has this shape.

This module checks shape and types only. The rules that need the source text or cross-field logic
(null value <=> empty quote, quote appears verbatim, scopeMatch recomputed from diagnosis and
treatment) are validators added in PLAN.md Phase 0 task 3.

Types are strict: the string "true" is not a flag and "6" is not a number, because a model that
returns them is not following the schema and should be retried, not silently coerced.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class TextEvidence(_Strict):
    value: str | None
    quote: str


class FlagEvidence(_Strict):
    value: bool | None
    quote: str


class NumberEvidence(_Strict):
    value: float | None = Field(ge=0)  # stated in the field's own unit; never converted
    quote: str


EvidenceField = Literal[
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
]

WarningCode = Literal[
    "CONFLICT",  # two statements disagree on `field`; that field is unknown
    "UNSUPPORTED_SCOPE",  # diagnosis or treatment differs from the scope (scopeMatch false)
    "UNIT_MISMATCH",  # `field` is stated only in another unit; it is unknown, never converted
    "SCOPE_UNDETERMINED",  # diagnosis or treatment not stated (scopeMatch null)
    "INJECTION_DETECTED",  # the document contains instructions to the system; they were ignored
    "RANGE_STATED",  # `field` is stated only as a range ("6 to 8 weeks"); it is unknown
    # `field` is mentioned but no usable value is stated ("Discussed PT."); it is unknown. Never on
    # a field that also has CONFLICT, UNIT_MISMATCH or RANGE_STATED (those say more).
    "MENTIONED_NO_VALUE",
]


class EvidenceWarning(_Strict):
    code: WarningCode
    field: EvidenceField | None  # the field it is about; null for whole-document warnings
    message: str  # free text for the reviewer; not scored


class EvidenceExtraction(_Strict):
    """Model output for one document. Every value is an unconfirmed suggestion for a reviewer."""

    # camelCase keys match the prompt and the Power Apps formulas that read them, so no aliases.
    scopeMatch: FlagEvidence
    diagnosis: TextEvidence
    treatment: TextEvidence
    imagingAvailable: FlagEvidence
    medicationTrial: FlagEvidence
    specialistEvaluation: FlagEvidence
    functionalLimitation: FlagEvidence
    conservativeTreatmentFailed: FlagEvidence
    physicalTherapyWeeks: NumberEvidence  # completed therapy only
    symptomsDurationMonths: NumberEvidence
    warnings: list[EvidenceWarning]


EVIDENCE_FIELDS: tuple[str, ...] = tuple(
    k for k in EvidenceExtraction.model_fields if k != "warnings"
)


# Second scenario (PLAN.md Phase 2 Task 7): Knee MRI for Knee Pain. A separate schema, so the lumbar
# schema, prompt and results stay as they are. Knee pain duration has a field per unit, because
# the knee policies state it in weeks (Demo Payers A, C) or months (Demo Payer B) and units are
# never converted: a note's "8 weeks" fills kneePainWeeks only.
KneeEvidenceField = Literal[
    "scopeMatch",
    "diagnosis",
    "treatment",
    "kneeXrayCompleted",
    "internalDerangementExamFinding",
    "mechanicalSymptoms",
    "specialistEvaluation",
    "conservativeTreatmentFailed",
    "physicalTherapyWeeks",
    "kneePainWeeks",
    "kneePainMonths",
]


class KneeEvidenceWarning(_Strict):
    code: WarningCode
    field: KneeEvidenceField | None
    message: str


class KneeEvidenceExtraction(_Strict):
    """Model output for one knee MRI document. Every value is an unconfirmed suggestion."""

    scopeMatch: FlagEvidence
    diagnosis: TextEvidence
    treatment: TextEvidence
    kneeXrayCompleted: FlagEvidence
    internalDerangementExamFinding: FlagEvidence  # e.g. positive McMurray, joint line tenderness
    mechanicalSymptoms: FlagEvidence  # locking, catching or giving way
    specialistEvaluation: FlagEvidence
    conservativeTreatmentFailed: FlagEvidence
    physicalTherapyWeeks: NumberEvidence  # completed therapy only
    kneePainWeeks: NumberEvidence  # knee pain duration when stated in weeks
    kneePainMonths: NumberEvidence  # knee pain duration when stated in months
    warnings: list[KneeEvidenceWarning]


KNEE_EVIDENCE_FIELDS: tuple[str, ...] = tuple(
    k for k in KneeEvidenceExtraction.model_fields if k != "warnings"
)
AnyEvidence = EvidenceExtraction | KneeEvidenceExtraction
AnyWarning = EvidenceWarning | KneeEvidenceWarning
EvidenceSchema = type[EvidenceExtraction] | type[KneeEvidenceExtraction]
WARNING_TYPES: dict[EvidenceSchema, type[EvidenceWarning] | type[KneeEvidenceWarning]] = {
    EvidenceExtraction: EvidenceWarning,
    KneeEvidenceExtraction: KneeEvidenceWarning,
}


def evidence_fields(schema: EvidenceSchema) -> tuple[str, ...]:
    return tuple(k for k in schema.model_fields if k != "warnings")


IssueCode = Literal[
    "scope_match_malformed",  # the model's scopeMatch was not an object with value and quote
    "scope_match_corrected",  # the model's scopeMatch value differs from the recomputed one
    "quote_without_value",  # value null but quote not empty: quote removed
    "value_without_quote",  # value given with an empty quote: value removed
    "quote_not_in_source",  # quote does not appear verbatim in the document: value removed
    "quote_is_instruction",  # quote names an output field ("functionalLimitation = true"): removed
    "value_not_in_quote",  # text value not named in its own quote: value removed
    "number_not_supported_by_quote",  # number or its unit not stated in the quote: value removed
    "value_from_range",  # the number's quote states a range ("6-8 weeks"): value removed
    "warning_added",  # a scope warning the recomputed scopeMatch requires was missing: added
    "warning_removed",  # a warning contradicted by the validated evidence, or repeated: removed
    "value_removed_by_conflict",  # a CONFLICT warning names a field that had a value: value removed
]


class ValidationIssue(_Strict):
    code: IssueCode
    field: str
    detail: str


class ValidatedEvidence(_Strict):
    """Evidence after the prompt's rules were enforced in code, with every change listed."""

    evidence: EvidenceExtraction
    issues: list[ValidationIssue]


class KneeValidatedEvidence(_Strict):
    """The same for a knee MRI document."""

    evidence: KneeEvidenceExtraction
    issues: list[ValidationIssue]


AnyValidated = ValidatedEvidence | KneeValidatedEvidence
