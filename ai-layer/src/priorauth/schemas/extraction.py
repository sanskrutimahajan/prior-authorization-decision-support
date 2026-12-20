"""Extraction output: values per document with located evidence, merged per field."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from priorauth.schemas.fields import FIELD_ID, Assertion

Value = str | int | float


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Evidence(_Strict):
    """Where a value was found: page (1-based) and offsets in that page's ingested text."""

    doc_id: str = Field(min_length=1)
    page: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int
    quote: str = Field(min_length=1)

    @model_validator(mode="after")
    def _span_matches_quote(self) -> Evidence:
        if self.end - self.start != len(self.quote):
            raise ValueError("end - start must equal len(quote)")
        return self


class ExtractedValue(_Strict):
    field_id: str = Field(pattern=FIELD_ID)
    doc_id: str = Field(min_length=1)
    status: Literal["found", "not_found"]
    raw: str | None = None  # the value as the model wrote it
    value: Value | None = None  # normalized
    assertion: Assertion | None = None  # findings only
    evidence: Evidence | None = None
    flags: list[str] = Field(default_factory=list)  # why a model answer was rejected, etc.

    @model_validator(mode="after")
    def _found_needs_value_and_evidence(self) -> ExtractedValue:
        if self.status == "found" and (self.value is None or self.evidence is None):
            raise ValueError(
                f"{self.field_id}: a found value needs a normalized value and evidence"
            )
        if self.status == "not_found" and (self.value is not None or self.evidence is not None):
            raise ValueError(f"{self.field_id}: not_found carries no value or evidence")
        return self


class FieldResult(_Strict):
    field_id: str = Field(pattern=FIELD_ID)
    status: Literal["found", "not_found", "conflicting"]
    values: list[Value] = Field(default_factory=list)  # findings: "item|assertion"
    evidence: list[Evidence] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)


class ValidationResult(_Strict):
    id: str
    kind: Literal["data_check", "criterion_requirement"]
    status: Literal["pass", "fail", "not_evaluable"]
    detail: str


class DocumentExtraction(_Strict):
    doc_id: str
    doc_type: str
    fields_requested: list[str]
    values: list[ExtractedValue]
    model_output_valid: bool
    attempts: int = Field(ge=0)


class CaseExtraction(_Strict):
    case_id: str
    model: str
    model_digest: str
    prompt_version: str
    fieldset_version: str
    documents: list[DocumentExtraction]
    fields: list[FieldResult]
    validations: list[ValidationResult]

    def field(self, field_id: str) -> FieldResult:
        return next(f for f in self.fields if f.field_id == field_id)
