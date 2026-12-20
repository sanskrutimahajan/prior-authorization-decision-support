"""Extraction field definitions: what to pull out of documents, declared per pack, not in code.

A pack's `extraction/fields.yaml` lists the fields its criteria need. Extraction, normalization and
scoring are driven by these definitions, so a new service or payer means a new file, not new code.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FIELD_ID = r"^[a-z][a-z0-9_]*$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FieldType(StrEnum):
    DATE = "date"  # normalized to ISO 8601 (YYYY-MM-DD)
    NUMBER = "number"  # normalized to the field's canonical unit
    INTEGER = "integer"
    TEXT = "text"  # free text, e.g. a person's name
    CATEGORY = "category"  # one canonical value from `categories`
    FINDINGS = "findings"  # zero or more canonical items, each with an assertion


class Assertion(StrEnum):
    PRESENT = "present"  # stated as true for the patient
    NEGATED = "negated"  # stated as absent ("denies ...", "no ...")
    FAMILY = "family"  # attributed to a relative, not the patient


class FieldDef(_Strict):
    id: str = Field(pattern=FIELD_ID)
    type: FieldType
    description: str = Field(min_length=1)  # what counts as this field; shown to the model
    doc_types: list[str] = Field(min_length=1)  # document types where the field is expected
    unit: str | None = None  # canonical unit (number fields)
    unit_aliases: dict[str, float] = Field(default_factory=dict)  # written unit -> factor
    plausible_range: tuple[float, float] | None = None  # outside this, a value is flagged
    categories: dict[str, list[str]] = Field(default_factory=dict)  # canonical -> synonyms
    assertions: list[Assertion] = Field(default_factory=list)  # findings fields only
    normalize_as: Literal["person_name"] | None = None  # extra cleanup for text fields

    @model_validator(mode="after")
    def _consistent(self) -> FieldDef:
        needs_categories = self.type in (FieldType.CATEGORY, FieldType.FINDINGS)
        if needs_categories != bool(self.categories):
            raise ValueError(
                f"{self.id}: categories are required for, and only for, category/findings"
            )
        if (self.type is FieldType.FINDINGS) != bool(self.assertions):
            raise ValueError(f"{self.id}: assertions are required for, and only for, findings")
        numeric = self.type in (FieldType.NUMBER, FieldType.INTEGER)
        if not numeric and (self.unit or self.unit_aliases or self.plausible_range):
            raise ValueError(f"{self.id}: unit and range apply to number/integer fields only")
        if self.unit_aliases and not self.unit:
            raise ValueError(f"{self.id}: unit_aliases need a canonical unit")
        if self.normalize_as and self.type is not FieldType.TEXT:
            raise ValueError(f"{self.id}: normalize_as applies to text fields only")
        if self.plausible_range and self.plausible_range[0] > self.plausible_range[1]:
            raise ValueError(f"{self.id}: plausible_range is reversed")
        return self


class Validation(_Strict):
    """A cross-field check run after extraction; results are shown to the reviewer."""

    id: str = Field(pattern=FIELD_ID)
    type: Literal["date_order"]
    earlier: str = Field(pattern=FIELD_ID)
    later: str = Field(pattern=FIELD_ID)
    kind: Literal["data_check", "criterion_requirement"]
    criterion: str | None = None  # the criterion whose text requires it (criterion_requirement)
    description: str = Field(min_length=1)


class FieldSet(_Strict):
    fieldset_version: str = Field(min_length=1)
    fields: list[FieldDef] = Field(min_length=1)
    validations: list[Validation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> FieldSet:
        ids = [f.id for f in self.fields]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate field id")
        by_id = {f.id: f for f in self.fields}
        for v in self.validations:
            for fid in (v.earlier, v.later):
                if fid not in by_id or by_id[fid].type is not FieldType.DATE:
                    raise ValueError(f"validation {v.id}: {fid!r} is not a date field")
            if (v.kind == "criterion_requirement") != (v.criterion is not None):
                raise ValueError(f"validation {v.id}: criterion is set exactly for requirements")
        return self

    def field(self, field_id: str) -> FieldDef:
        for f in self.fields:
            if f.id == field_id:
                return f
        raise KeyError(field_id)
