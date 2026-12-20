"""Build the model's output schema and field instructions from a pack's field definitions.

For each document, only the fields whose `doc_types` include that document's type are requested.
Scalar fields come back as {found, value, page, quote}; findings fields as a list of
{item, assertion, page, quote}. Category values and finding items are constrained to the pack's
canonical names by the JSON schema itself. Empty strings and page 0 mean "not found" (the schema
avoids nullable types, which keeps the constrained-decoding grammar simple).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, create_model

from priorauth.schemas.fields import FieldDef, FieldSet, FieldType


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ScalarOut(_Out):
    found: bool
    value: str  # exactly as written in the document ("" when not found)
    page: int = Field(ge=0)  # 0 when not found
    quote: str  # exact text copied from the document ("" when not found)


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


def _scalar_schema(f: FieldDef) -> dict[str, Any]:
    value: dict[str, Any] = {"type": "string"}
    if f.type is FieldType.CATEGORY:
        value = {"type": "string", "enum": ["", *f.categories]}
    return {
        "type": "object",
        "properties": {
            "found": {"type": "boolean"},
            "value": value,
            "page": {"type": "integer"},
            "quote": {"type": "string"},
        },
        "required": ["found", "value", "page", "quote"],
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


def output_schema(fields: list[FieldDef]) -> dict[str, Any]:
    props = {
        f.id: _findings_schema(f) if f.type is FieldType.FINDINGS else _scalar_schema(f)
        for f in fields
    }
    return {"type": "object", "properties": props, "required": [f.id for f in fields]}


def output_model(fields: list[FieldDef]) -> type[BaseModel]:
    """Pydantic model that validates the model's JSON for exactly these fields."""
    spec: dict[str, Any] = {
        f.id: (FindingsOut if f.type is FieldType.FINDINGS else ScalarOut, ...) for f in fields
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
