"""Evidence extracted from one case document, as `ai/prompt.txt` asks the model to return it.

The shape follows the prompt exactly: eleven keys, every key except `warnings` an object with
`value` and `quote`. Types follow the prompt's wording:
- diagnosis, treatment: "a string or null"
- scopeMatch and the five evidence flags: "true, false or null"
- physicalTherapyWeeks, symptomsDurationMonths: "a nonnegative number ... or null"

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
    warnings: list[str]


EVIDENCE_FIELDS: tuple[str, ...] = tuple(
    k for k in EvidenceExtraction.model_fields if k != "warnings"
)


IssueCode = Literal[
    "scope_match_malformed",  # the model's scopeMatch was not an object with value and quote
    "scope_match_corrected",  # the model's scopeMatch value differs from the recomputed one
    "quote_without_value",  # value null but quote not empty: quote removed
    "value_without_quote",  # value given with an empty quote: value removed
    "quote_not_in_source",  # quote does not appear verbatim in the document: value removed
    "value_not_in_quote",  # text value not named in its own quote: value removed
    "number_not_supported_by_quote",  # number or its unit not stated in the quote: value removed
]


class ValidationIssue(_Strict):
    code: IssueCode
    field: str
    detail: str


class ValidatedEvidence(_Strict):
    """Evidence after the prompt's rules were enforced in code, with every change listed."""

    evidence: EvidenceExtraction
    issues: list[ValidationIssue]
