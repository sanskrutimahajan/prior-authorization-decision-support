"""Field definitions: validation rules and checklist bindings."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from priorauth.policy.fields import binding_errors
from priorauth.schemas.fields import FieldDef, FieldSet
from priorauth.schemas.policy import Checklist


def _f(**kw: Any) -> FieldDef:
    base: dict[str, Any] = {"id": "x", "type": "text", "description": "d", "doc_types": ["note"]}
    return FieldDef.model_validate({**base, **kw})


def test_valid_definitions() -> None:
    _f()
    _f(type="number", unit="hours", unit_aliases={"h": 1}, plausible_range=[0, 14])
    _f(type="category", categories={"a": ["alpha"]})
    _f(type="findings", categories={"a": []}, assertions=["present", "negated"])


@pytest.mark.parametrize(
    "kw",
    [
        {"type": "category"},  # categories missing
        {"type": "text", "categories": {"a": []}},  # categories on a text field
        {"type": "findings", "categories": {"a": []}},  # assertions missing
        {"type": "category", "categories": {"a": []}, "assertions": ["present"]},
        {"type": "date", "unit": "days"},  # unit on a non-numeric field
        {"type": "number", "unit_aliases": {"h": 1}},  # aliases without a canonical unit
        {"type": "number", "plausible_range": [5, 1]},
        {"id": "Bad-Id"},
        {"doc_types": []},
    ],
)
def test_invalid_definitions(kw: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        _f(**kw)


def test_fieldset_lookup_and_duplicates() -> None:
    fs = FieldSet(fieldset_version="v1", fields=[_f(id="a"), _f(id="b")])
    assert fs.field("b").id == "b"
    with pytest.raises(KeyError):
        fs.field("c")
    with pytest.raises(ValidationError):
        FieldSet(fieldset_version="v1", fields=[_f(id="a"), _f(id="a")])


def test_binding_errors_both_directions(cpap_checklist: Checklist) -> None:
    data = cpap_checklist.model_dump(mode="json")
    data["criteria"][0]["fields"] = ["a", "missing_field"]
    checklist = Checklist.model_validate(data)
    fs = FieldSet(fieldset_version="v1", fields=[_f(id="a"), _f(id="unused")])
    assert binding_errors(checklist, fs) == [
        "CPAP-00: field 'missing_field' is not defined",
        "field 'unused' is not used by any criterion",
    ]


def test_validations_reference_date_fields() -> None:
    fields = [_f(id="a", type="date"), _f(id="b", type="date"), _f(id="t")]
    base = {
        "id": "v",
        "type": "date_order",
        "earlier": "a",
        "later": "b",
        "kind": "data_check",
        "description": "d",
    }
    FieldSet.model_validate({"fieldset_version": "v", "fields": fields, "validations": [base]})
    for bad in (
        {"later": "t"},
        {"later": "zz"},
        {"kind": "criterion_requirement"},
        {"criterion": "X-01"},
    ):
        with pytest.raises(ValidationError):
            FieldSet.model_validate(
                {"fieldset_version": "v", "fields": fields, "validations": [{**base, **bad}]}
            )
    with pytest.raises(ValidationError):
        _f(type="date", normalize_as="person_name")
