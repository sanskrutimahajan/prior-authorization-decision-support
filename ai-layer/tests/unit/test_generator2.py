"""gen-2.0: same cases and labels as gen-1.1, field gold consistent with the drawn facts."""

from __future__ import annotations

import datetime as dt
import random

import pytest

from priorauth.schemas.policy import Checklist
from priorauth_datagen.generate_docs import assign_scanned
from priorauth_datagen.generator import PROFILES, Design, _facts, criterion_labels
from priorauth_datagen.generator2 import draft_case, finish_case, fmt_date
from priorauth_datagen.paged import GEOMETRIES, layout
from priorauth_datagen.roster import RosterPatient

PATIENT = RosterPatient(
    patient_id="p-1",
    given="Ana",
    family="Silva",
    gender="female",
    birth_date="1961-04-09",
    background_conditions=["Anemia", "Osteoarthritis of knee"],
    source_bundle="x.json",
)
FIELDS = [
    "birth_date",
    "osa_diagnosis",
    "evaluation_visit_date",
    "sleep_test_date",
    "test_ordering_physician",
    "test_supervising_physician",
    "sleep_test_type",
    "sleep_test_channels",
    "respiratory_event_index",
    "respiratory_event_index_type",
    "recording_hours",
    "respiratory_event_count",
    "hypopnea_airflow_reduction_pct",
    "hypopnea_min_duration_seconds",
    "hypopnea_desaturation_pct",
    "sleep_symptoms",
    "comorbid_conditions",
]


def _build(design: Design, checklist: Checklist, seed: int = 7):  # type: ignore[no-untyped-def]
    d = draft_case("cpap_001", 1, PATIENT, design, seed)
    laid = {doc.doc_id: layout(doc, GEOMETRIES[doc.geometry]) for doc in d.docs}
    return finish_case(d, laid, {k: "text_layer" for k in laid}, checklist.case_logic, FIELDS)


def _answer(key, field_id):  # type: ignore[no-untyped-def]
    return next(a for a in key.field_answers if a.field_id == field_id)


@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_every_profile_keeps_gen11_labels(profile: str, cpap_checklist: Checklist) -> None:
    overrides = PROFILES[profile][1]
    design = Design(profile=profile, **overrides)  # type: ignore[arg-type]
    for messy in (False, True):
        des = Design(**{**design.__dict__, "messy": messy})
        key = _build(des, cpap_checklist)
        labels = [(c, v, p, list(h)) for c, v, p, h in criterion_labels(des)]
        assert [
            (c.criterion_id, c.expected, c.planting, c.hard_cases) for c in key.criteria
        ] == labels
        for doc in key.documents:
            for page in doc.pages:
                page.encode("latin-1")


def test_values_come_from_gen11_facts(cpap_checklist: Checklist) -> None:
    design = Design(profile="complete_ahi15", route="A", test="t3")
    key = _build(design, cpap_checklist, seed=11)
    f = _facts(design, random.Random(11))
    assert _answer(key, "sleep_test_date").values == [f.study_date.isoformat()]
    assert _answer(key, "respiratory_event_index").values == [f.ahi]
    assert _answer(key, "recording_hours").values == [f.tst]
    assert _answer(key, "sleep_test_type").values == ["hst_type_iii"]
    assert _answer(key, "sleep_test_channels").values == [4]
    assert _answer(key, "birth_date").values == ["1961-04-09"]


def test_hard_profiles_have_the_intended_field_gold(cpap_checklist: Checklist) -> None:
    conflict = _build(Design(profile="c", route="conflict"), cpap_checklist)
    assert _answer(conflict, "respiratory_event_index").status == "conflicting"
    neg = _build(Design(profile="n", route="neg"), cpap_checklist)
    assert {v.split("|")[1] for v in _answer(neg, "sleep_symptoms").values} == {"negated"}
    fam = _build(Design(profile="f", route="fam"), cpap_checklist)
    assert sorted(_answer(fam, "comorbid_conditions").values) == [
        "history of stroke|family",
        "hypertension|family",
    ]
    for design, field, status in (
        # mentioned without a usable value (ADR 027)
        (Design(profile="o", p02="ambiguous"), "test_ordering_physician", "unusable"),
        (Design(profile="u", p01="undated"), "evaluation_visit_date", "unusable"),
        (Design(profile="t", p06="ambiguous"), "recording_hours", "unusable"),
        (Design(profile="v", p07="vague"), "hypopnea_desaturation_pct", "unusable"),
        (Design(profile="d", p00="no_dx"), "osa_diagnosis", "unusable"),
        # not mentioned at all
        (Design(profile="a", p01="absent"), "evaluation_visit_date", "not_found"),
        (Design(profile="b", p02="absent"), "test_ordering_physician", "not_found"),
        (Design(profile="c", p07="absent"), "hypopnea_desaturation_pct", "not_found"),
    ):
        answer = _answer(_build(design, cpap_checklist), field)
        assert (answer.status, answer.values) == (status, []), field
    low = _build(Design(profile="l", route="low", p00="no_dx"), cpap_checklist)
    assert _answer(low, "osa_diagnosis").values == ["absent"]


def test_date_styles() -> None:
    d = dt.date(2026, 5, 8)
    assert [fmt_date(d, s) for s in ("iso", "us", "long", "dmy", "short")] == [
        "2026-05-08",
        "05/08/2026",
        "May 8, 2026",
        "08-May-2026",
        "5/8/26",
    ]


def test_assign_scanned_is_exact_per_split_and_type() -> None:
    drafts = [draft_case(f"cpap_{i:03d}", i, PATIENT, Design(profile="x"), i) for i in range(1, 21)]
    split = {"dev": [d.case_id for d in drafts[:10]], "test": [d.case_id for d in drafts[10:]]}
    chosen = assign_scanned(drafts, split, 0.3, seed=1)
    for name, ids in split.items():
        for doc_type in ("sleep_report", "office_note", "problem_list"):
            n = sum(1 for c in ids if f"{c}/{doc_type}_{c[-3:]}" in chosen)
            assert n == 3, (name, doc_type)
    assert chosen == assign_scanned(drafts, split, 0.3, seed=1)
