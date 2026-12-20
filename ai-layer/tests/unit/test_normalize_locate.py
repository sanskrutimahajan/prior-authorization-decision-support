"""Normalization by field type and quote location in page text."""

from __future__ import annotations

from typing import Any

import pytest

from priorauth.extraction.normalize import (
    NormalizationError,
    normalize_value,
    ocr_clean,
    parse_date,
    value_in_quote,
)
from priorauth.grounding.locate import locate
from priorauth.schemas.fields import FieldDef

PIVOT = 30


def _f(**kw: Any) -> FieldDef:
    base: dict[str, Any] = {"id": "f", "type": "text", "description": "d", "doc_types": ["x"]}
    return FieldDef.model_validate({**base, **kw})


HOURS = _f(
    type="number",
    unit="hours",
    unit_aliases={"hours": 1, "h": 1, "minutes": 1 / 60, "min": 1 / 60},
    plausible_range=[0, 14],
)


@pytest.mark.parametrize(
    ("raw", "iso"),
    [
        ("2026-05-08", "2026-05-08"),
        ("05/08/2026", "2026-05-08"),
        ("5/8/26", "2026-05-08"),
        ("11/14/52", "1952-11-14"),
        ("May 8, 2026", "2026-05-08"),
        ("08-May-2026", "2026-05-08"),
        ("19-Sép-1964", "1964-09-19"),  # OCR accent
        ("1954-05- 18", "1954-05-18"),  # OCR space
        ("DOS: Sept 3 2025", "2025-09-03"),
    ],
)
def test_dates(raw: str, iso: str) -> None:
    assert parse_date(raw, PIVOT) == iso


@pytest.mark.parametrize("raw", ["[not recorded]", "13/45/2026", "Feb 30, 2026"])
def test_bad_dates(raw: str) -> None:
    with pytest.raises(NormalizationError):
        parse_date(raw, PIVOT)


def test_numbers_and_units() -> None:
    assert normalize_value("6.1 hours", HOURS, "", PIVOT) == (6.1, [])
    assert normalize_value("366 minutes", HOURS, "", PIVOT) == (6.1, [])
    assert normalize_value("1.3-h", HOURS, "", PIVOT) == (1.3, [])
    assert normalize_value("366", HOURS, "Total sleep time: 366 min", PIVOT) == (6.1, [])
    assert normalize_value("6.1", HOURS, "Total sleep time 6.1", PIVOT) == (6.1, ["unit_assumed"])
    with pytest.raises(NormalizationError, match="plausible range"):
        normalize_value("366", HOURS, "", PIVOT)  # no unit anywhere: 366 hours is implausible
    with pytest.raises(NormalizationError):
        normalize_value("see technician log", HOURS, "", PIVOT)


def test_integer_category_text() -> None:
    integer = _f(type="integer")
    assert normalize_value("{7}", integer, "", PIVOT) == (7, [])
    with pytest.raises(NormalizationError):
        normalize_value("7.5", integer, "", PIVOT)
    cat = _f(type="category", categories={"AHI": ["apnea-hypopnea index"], "RDI": []})
    assert normalize_value("Apnea-Hypopnea  Index", cat, "", PIVOT) == ("AHI", [])
    with pytest.raises(NormalizationError):
        normalize_value("ODI", cat, "", PIVOT)
    name = _f(normalize_as="person_name")
    for raw in (
        "Dr. Helen Okafor, MD",
        "Helen Okafor, MD, Diplomate in Sleep Medicine",
        "dr helen okafor",
        "Dr. Tomas Herrera, \u2018MD (treating physician)",
    ):
        value, _ = normalize_value(raw, name, "", PIVOT)
        assert value in ("Helen Okafor", "Tomas Herrera")
    with pytest.raises(NormalizationError):
        normalize_value("________", name, "", PIVOT)
    assert normalize_value("  free   text ", _f(), "", PIVOT) == ("free text", [])
    with pytest.raises(NormalizationError):
        normalize_value("  ", _f(), "", PIVOT)
    with pytest.raises(NormalizationError):
        normalize_value(
            "x", _f(type="findings", categories={"a": []}, assertions=["present"]), "", PIVOT
        )


def test_value_in_quote() -> None:
    assert value_in_quote("23.4 events/hour", 23.4, HOURS, "AHI: 23.4 events/hour", PIVOT)
    assert value_in_quote("23.4", 23.4, HOURS, "AHI: 23.4 /h", PIVOT)
    assert not value_in_quote("23.4", 23.4, HOURS, "Supine AHI: 31.2 /h", PIVOT)
    assert not value_in_quote("3.4", 3.4, HOURS, "AHI: 23.4 /h", PIVOT)
    date = _f(type="date")
    assert value_in_quote("2026-05-08", "2026-05-08", date, "Study date: 05/08/2026", PIVOT)
    assert not value_in_quote("2026-05-08", "2026-05-08", date, "Study date: 05/09/2026", PIVOT)
    assert not value_in_quote("2026-05-08", "2026-05-08", date, "Study date: pending", PIVOT)
    name = _f(normalize_as="person_name")
    assert value_in_quote("Helen Okafor", "Helen Okafor", name, "Dr. HELEN OKAFOR, MD", PIVOT)
    assert not value_in_quote("Helen Okafor", "Helen Okafor", name, "Dr. Victor Nakamura", PIVOT)
    cat = _f(type="category", categories={"a": []})
    assert value_in_quote("a", "a", cat, "anything", PIVOT)


def test_ocr_clean() -> None:
    assert ocr_clean("G47. 33  and  Sép") == "G47.33 and Sep"


def test_locate() -> None:
    page = "Line one\nAHI: 23.4\nevents/hour   overall."
    assert locate("AHI: 23.4", page) == (9, 18)
    s, e = locate("23.4 events/hour overall", page)  # type: ignore[misc]
    assert page[s:e] == "23.4\nevents/hour   overall"
    assert locate("AHI: 32.4", page) is None
    assert locate("   ", page) is None


def test_leading_number_rule_and_item_in_quote() -> None:
    from priorauth.extraction.normalize import item_in_quote

    integer = _f(type="integer")
    assert normalize_value(">=10", integer, "", PIVOT) == (10, [])
    assert normalize_value(": 119", integer, "", PIVOT) == (119, [])
    with pytest.raises(NormalizationError):
        normalize_value(": airflow/effort/HR/SpO2", integer, "", PIVOT)
    with pytest.raises(NormalizationError):
        normalize_value("SpO2 nadir 87%", HOURS, "", PIVOT)
    assert not value_in_quote("airflow SpO2", 2, integer, "4 ch: airflow/SpO2", PIVOT)
    cond = _f(type="findings", categories={"hypertension": ["HTN"]}, assertions=["family"])
    assert item_in_quote("hypertension", cond, "father - HTN")
    assert item_in_quote("hypertension", cond, "Father with HYPERTENSION")
    assert not item_in_quote("hypertension", cond, "Family history: noncontributory,")


def test_person_names_in_either_order() -> None:
    name = _f(normalize_as="person_name")
    for raw in (
        "Okafor, Helen",
        "Okafor, Helen MD",
        "Dr. Helen Okafor, MD",
        "Helen Okafor, D-ABSM",
    ):
        assert normalize_value(raw, name, "", PIVOT)[0] == "Helen Okafor", raw
