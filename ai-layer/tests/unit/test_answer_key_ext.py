"""Answer-key extensions for paged documents and field-level gold."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from priorauth.schemas.answer_key import FieldAnswer, GoldLocation, PlantedSpan


def test_gold_location_quote_must_match_offsets() -> None:
    GoldLocation(page=1, start=3, end=7, quote="23.4")
    with pytest.raises(ValidationError):
        GoldLocation(page=1, start=3, end=9, quote="23.4")
    with pytest.raises(ValidationError):
        GoldLocation(page=0, start=0, end=1, quote="x")


def test_planted_span_page_is_optional() -> None:
    assert PlantedSpan(doc_id="d", start=0, end=4).page is None
    assert PlantedSpan(doc_id="d", start=0, end=4, page=2).page == 2


@pytest.mark.parametrize(
    ("status", "values", "ok"),
    [
        ("found", [1.0], True),
        ("not_found", [], True),
        ("conflicting", [1.0, 2.0], True),
        ("found", [], False),
        ("not_found", [1.0], False),
        ("conflicting", [1.0], False),
    ],
)
def test_field_answer_status_matches_values(status: str, values: list[float], ok: bool) -> None:
    if ok:
        FieldAnswer(field_id="f", status=status, values=values)  # type: ignore[arg-type]
    else:
        with pytest.raises(ValidationError):
            FieldAnswer(field_id="f", status=status, values=values)  # type: ignore[arg-type]
