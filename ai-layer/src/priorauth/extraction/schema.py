"""Build the model's output schema and field instructions from a pack's field definitions.

For each document, only the fields whose `doc_types` include that document's type are requested.
Scalar fields come back as {found, value, page, quote}; findings fields as a list of
{item, assertion, page, quote}. Category values and finding items are constrained to the pack's
canonical names by the JSON schema itself. Empty strings and page 0 mean "not found" (the schema
avoids nullable types, which keeps the constrained-decoding grammar simple).

Output schema version 2 (ADR 027) replaces the scalar `found` flag with
`status: found | mentioned_without_value | not_found`. `mentioned_without_value` means the document
refers to the field but gives no usable value (an undated visit, an unsigned order); it needs a
quote of that mention and no value. Findings fields are the same in both versions.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

from priorauth.schemas.fields import FieldDef, FieldSet, FieldType


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ScalarOut(_Out):
    found: bool
    value: str  # exactly as written in the document ("" when not found)
    page: int = Field(ge=0)  # 0 when not found
    quote: str  # exact text copied from the document ("" when not found)


class ScalarOutV2(_Out):
    status: Literal["found", "mentioned_without_value", "not_found"]
    value: str  # "" unless found
    page: int = Field(ge=0)  # 0 when not found
    quote: str  # the value's line, or the unusable mention ("" when not found)


SCALAR_STATUSES = ["found", "mentioned_without_value", "not_found"]
OUTPUT_SCHEMA_VERSIONS = (1, 2)


class FindingItemOut(_Out):
    # Lenient on purpose: an item without a quote is rejected later, item by item, so one bad item
    # does not discard the rest of the document's answer.
    item: str
    assertion: str
    page: int = Field(ge=0)
    quote: str


class FindingsOut(_Out):
    items: list[FindingItemOut]


def fields_for(fieldset: FieldSet, doc_type: str) -> list[FieldDef]:
    return [f for f in fieldset.fields if doc_type in f.doc_types]


def _scalar_schema(f: FieldDef, version: int = 1) -> dict[str, Any]:
    value: dict[str, Any] = {"type": "string"}
    if f.type is FieldType.CATEGORY:
        value = {"type": "string", "enum": ["", *f.categories]}
    flag: tuple[str, dict[str, Any]] = (
        ("found", {"type": "boolean"})
        if version == 1
        else ("status", {"type": "string", "enum": SCALAR_STATUSES})
    )
    return {
        "type": "object",
        "properties": {
            flag[0]: flag[1],
            "value": value,
            "page": {"type": "integer"},
            "quote": {"type": "string"},
        },
        "required": [flag[0], "value", "page", "quote"],
    }


def _findings_schema(f: FieldDef) -> dict[str, Any]:
    item = {
        "type": "object",
        "properties": {
            "item": {"type": "string", "enum": list(f.categories)},
            "assertion": {"type": "string", "enum": [a.value for a in f.assertions]},
            "page": {"type": "integer"},
            "quote": {"type": "string"},
        },
        "required": ["item", "assertion", "page", "quote"],
    }
    return {
        "type": "object",
        "properties": {"items": {"type": "array", "items": item}},
        "required": ["items"],
    }


def _check_version(version: int) -> None:
    if version not in OUTPUT_SCHEMA_VERSIONS:
        raise ValueError(f"unknown output schema version {version}")


def output_schema(fields: list[FieldDef], version: int = 1) -> dict[str, Any]:
    _check_version(version)
    props = {
        f.id: _findings_schema(f) if f.type is FieldType.FINDINGS else _scalar_schema(f, version)
        for f in fields
    }
    return {"type": "object", "properties": props, "required": [f.id for f in fields]}


def output_model(fields: list[FieldDef], version: int = 1) -> type[BaseModel]:
    """Pydantic model that validates the model's JSON for exactly these fields."""
    _check_version(version)
    scalar = ScalarOut if version == 1 else ScalarOutV2
    spec: dict[str, Any] = {
        f.id: (FindingsOut if f.type is FieldType.FINDINGS else scalar, ...) for f in fields
    }
    return create_model("DocumentOut", __config__=ConfigDict(extra="forbid", frozen=True), **spec)


_TYPE_HINT = {
    FieldType.DATE: "a date, copied as written",
    FieldType.NUMBER: "a number with its unit, copied as written",
    FieldType.INTEGER: "a whole number, copied as written",
    FieldType.TEXT: "text, copied as written",
    FieldType.CATEGORY: "one of the allowed values",
    FieldType.FINDINGS: "a list; one entry per item mentioned",
}


def field_instructions(fields: list[FieldDef]) -> str:
    lines = []
    for f in fields:
        line = f"- `{f.id}` ({_TYPE_HINT[f.type]}): {f.description}"
        if f.type is FieldType.CATEGORY:
            line += " Allowed values: " + ", ".join(f"`{c}`" for c in f.categories) + "."
        if f.type is FieldType.FINDINGS:
            line += " Items: " + ", ".join(f"`{c}`" for c in f.categories) + "."
            line += " Assertion for each: " + ", ".join(f"`{a.value}`" for a in f.assertions) + "."
        lines.append(line)
    return "\n".join(lines)
