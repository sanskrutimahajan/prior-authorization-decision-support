from __future__ import annotations

import random

import pytest

from priorauth.schemas.evidence import CaseResult, Verdict
from priorauth.schemas.policy import Checklist
from priorauth_datagen.generator import PROFILES, Design, HardCase, build_case, plan_designs
from priorauth_datagen.roster import RosterPatient

PATIENT = RosterPatient(
    patient_id="p1",
    given="Ada",
    family="Testcase",
    gender="female",
    birth_date="1960-01-02",
    background_conditions=["Asthma", "Hyperlipidemia"],
    source_bundle="x.json",
)


def _build(design: Design, checklist: Checklist, seed: int = 1):  # type: ignore[no-untyped-def]
    return build_case("cpap_001", 1, PATIENT, design, seed, checklist.case_logic)


def _expected(key, cid: str) -> Verdict:  # type: ignore[no-untyped-def]
    return next(c.expected for c in key.criteria if c.criterion_id == cid)


def test_plan_matches_profile_counts() -> None:
    designs = plan_designs(random.Random(0))
    assert len(designs) == sum(n for n, _ in PROFILES.values())
    assert sum(d.messy for d in designs) == 24


@pytest.mark.parametrize("seed", range(5))
def test_every_profile_builds_consistent_cases(cpap_checklist: Checklist, seed: int) -> None:
    for name, (_, overrides) in PROFILES.items():
        design = Design(profile=name, **overrides)  # type: ignore[arg-type]
        for messy in (False, True):
            docs, key = _build(Design(**{**design.__dict__, "messy": messy}), cpap_checklist, seed)
            assert [c.criterion_id for c in key.criteria] == [c.id for c in cpap_checklist.criteria]
            for c in key.criteria:
                for s in c.spans:
                    quote = docs[s.doc_id][s.start : s.end]
                    assert quote.strip() == quote and quote, (name, c.criterion_id)
            if name.startswith("complete"):
                assert key.expected_result is CaseResult.COMPLETE, name
            else:
                assert key.expected_result is CaseResult.INCOMPLETE, name


def test_build_is_deterministic(cpap_checklist: Checklist) -> None:
    d = Design(profile="p05_negation", route="neg", messy=True)
    assert _build(d, cpap_checklist, 9) == _build(d, cpap_checklist, 9)


def test_hard_case_labels(cpap_checklist: Checklist) -> None:
    _, key = _build(Design(profile="p05_negation", route="neg"), cpap_checklist)
    neg = next(c for c in key.criteria if c.criterion_id == "CPAP-05")
    assert (neg.expected, neg.hard_cases) == (Verdict.MISSING, [HardCase.NEGATION])
    _, key = _build(Design(profile="p04_conflicting_ahi", route="conflict"), cpap_checklist)
    assert _expected(key, "CPAP-04") is Verdict.UNCLEAR
    _, key = _build(Design(profile="p01_after_test", p01="after"), cpap_checklist)
    assert _expected(key, "CPAP-01") is Verdict.MISSING


def test_short_recordings_respect_two_hour_rule(cpap_checklist: Checklist) -> None:
    for seed in range(30):
        docs, key = _build(Design(profile="s", p06="short_fail"), cpap_checklist, seed)
        events = int(docs["sleep_report_001"].split("Total apneas + hypopneas: ")[1].split()[0])
        assert events < 30 and _expected(key, "CPAP-04") is Verdict.MET
        docs, key = _build(Design(profile="s", p06="short_ok"), cpap_checklist, seed)
        events = int(docs["sleep_report_001"].split("Total apneas + hypopneas: ")[1].split()[0])
        assert events >= 30 and _expected(key, "CPAP-06") is Verdict.MET


def test_no_diagnosis_is_unclear_but_low_ahi_is_missing(cpap_checklist: Checklist) -> None:
    docs, key = _build(Design(profile="p00_no_dx", p00="no_dx"), cpap_checklist)
    c00 = next(c for c in key.criteria if c.criterion_id == "CPAP-00")
    assert (c00.expected, c00.planting) == (Verdict.UNCLEAR, "ambiguous")
    quotes = [docs[s.doc_id][s.start : s.end] for s in c00.spans]
    assert any(q.startswith("Impression: Results forwarded") for q in quotes)
    assert any("Suspected obstructive sleep apnea" in q for q in quotes)
    assert any(q.startswith(("AHI", "RDI")) for q in quotes)
    _, key = _build(Design(profile="p00_low_ahi", route="low", p00="no_dx"), cpap_checklist)
    assert _expected(key, "CPAP-00") is Verdict.MISSING
