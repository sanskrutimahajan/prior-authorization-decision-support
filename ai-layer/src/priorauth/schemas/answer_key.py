"""Answer key for synthetic cases: where evidence was planted, or that it is absent.

Evaluator-only: never passed to prompts or pipeline code.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from priorauth.schemas.evidence import CaseResult, Verdict
from priorauth.schemas.fields import FIELD_ID, Assertion
from priorauth.schemas.policy import CRITERION_ID


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# Hard-case tags are plain strings declared by each pack's case generator.
HARD_CASE_TAG = r"^[a-z][a-z0-9_]*$"


class PlantedSpan(_Strict):
    doc_id: str = Field(min_length=1)
    start: int = Field(ge=0)
    end: int
    page: int | None = Field(default=None, ge=1)  # set for paged documents; offsets are per page

    @model_validator(mode="after")
    def _ordered(self) -> PlantedSpan:
        if self.end <= self.start:
            raise ValueError("end must be greater than start")
        return self


class CriterionKey(_Strict):
    criterion_id: str = Field(pattern=CRITERION_ID)
    expected: Verdict
    planting: Literal["planted", "absent", "ambiguous"]
    spans: list[PlantedSpan] = Field(default_factory=list)
    hard_cases: list[Annotated[str, Field(pattern=HARD_CASE_TAG)]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _planting_consistent(self) -> CriterionKey:
        if self.planting == "absent" and self.spans:
            raise ValueError("absent evidence cannot have spans")
        if self.planting == "absent" and self.expected is not Verdict.MISSING:
            raise ValueError("absent evidence must be expected 'missing'")
        if self.planting != "absent" and not self.spans:
            raise ValueError(f"{self.planting} evidence needs at least one span")
        if self.planting == "ambiguous" and self.expected is not Verdict.UNCLEAR:
            raise ValueError("ambiguous evidence must be expected 'unclear'")
        return self


class GoldLocation(_Strict):
    """Where a value is written: page (1-based) and offsets in that page's source text."""

    page: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int
    quote: str = Field(min_length=1)

    @model_validator(mode="after")
    def _span_matches_quote(self) -> GoldLocation:
        if self.end - self.start != len(self.quote):
            raise ValueError("end - start must equal len(quote)")
        return self


class DocumentKey(_Strict):
    """Source text of a rendered document and how it was rendered (evaluator-only)."""

    doc_id: str = Field(min_length=1)
    doc_type: str = Field(min_length=1)
    rendering: Literal["text_layer", "scanned"]
    pages: list[str] = Field(min_length=1)


class FieldMention(_Strict):
    """One value a document states for a field, with every place it is written; or (kind "unusable")
    a place where the document refers to the field without a usable value (ADR 027)."""

    field_id: str = Field(pattern=FIELD_ID)
    doc_id: str = Field(min_length=1)
    kind: Literal["value", "unusable"] = "value"
    value: str | int | float | None = None  # normalized: ISO date, canonical unit/category, or text
    assertion: Assertion | None = None  # findings fields only
    raw: str = Field(min_length=1)  # as written in the document
    locations: list[GoldLocation] = Field(min_length=1)

    @model_validator(mode="after")
    def _value_matches_kind(self) -> FieldMention:
        if (self.kind == "value") != (self.value is not None):
            raise ValueError(
                f"{self.field_id}: a value mention has a value; an unusable one has none"
            )
        if self.kind == "unusable" and self.assertion is not None:
            raise ValueError(f"{self.field_id}: an unusable mention carries no assertion")
        return self


class FieldAnswer(_Strict):
    """Case-level answer for a field after combining all documents."""

    field_id: str = Field(pattern=FIELD_ID)
    status: Literal["found", "not_found", "conflicting", "unusable"]
    values: list[str | int | float] = Field(default_factory=list)  # findings: "item|assertion"

    @model_validator(mode="after")
    def _status_matches_values(self) -> FieldAnswer:
        if (self.status in ("not_found", "unusable")) != (not self.values):
            raise ValueError(
                f"{self.field_id}: not_found or unusable exactly when there are no values"
            )
        if self.status == "conflicting" and len(self.values) < 2:
            raise ValueError(f"{self.field_id}: a conflict needs at least two values")
        return self


class CaseKey(_Strict):
    case_id: str = Field(min_length=1)
    checklist_version: str
    generator_version: str
    seed: int
    profile: str | None = None  # generator design label (evaluator-only)
    expected_result: CaseResult
    criteria: list[CriterionKey] = Field(min_length=1)
    documents: list[DocumentKey] = Field(default_factory=list)
    field_mentions: list[FieldMention] = Field(default_factory=list)
    field_answers: list[FieldAnswer] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> CaseKey:
        ids = [c.criterion_id for c in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate criterion in answer key")
        return self
