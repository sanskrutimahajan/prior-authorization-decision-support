from __future__ import annotations

from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.evidence import Verdict
from priorauth.schemas.policy import Checklist
from priorauth_datagen.generator import Design, build_case
from priorauth_datagen.roster import RosterPatient
from priorauth_evals import metrics
from priorauth_evals.baselines.regex_baseline import predict

M, X, U = Verdict.MET, Verdict.MISSING, Verdict.UNCLEAR
PATIENT = RosterPatient(
    patient_id="p1",
    given="Ada",
    family="Testcase",
    gender="female",
    birth_date="1960-01-02",
    background_conditions=["Asthma"],
    source_bundle="x.json",
)


def _case(checklist: Checklist, design: Design, n: int = 1) -> tuple[dict[str, str], CaseKey]:
    return build_case(f"cpap_{n:03d}", n, PATIENT, design, n, checklist.case_logic)


def test_perfect_predictions(cpap_checklist: Checklist) -> None:
    keys = [_case(cpap_checklist, Design(profile="p07_vague", p07="vague"))[1]]
    preds = {k.case_id: {c.criterion_id: c.expected for c in k.criteria} for k in keys}
    h = metrics.headline(keys, preds, cpap_checklist.case_logic)
    assert h["false_met_rate"] == 0.0 and h["case_accuracy"] == 1.0
    assert h["cases_all_criteria_correct"] == 1.0
    assert metrics.bootstrap(keys, preds, cpap_checklist.case_logic, n=20)["case_accuracy"] == [
        1.0,
        1.0,
    ]


def test_false_met_and_recall(cpap_checklist: Checklist) -> None:
    _, key = _case(cpap_checklist, Design(profile="p07_absent", p07="absent"))
    pred = {c.criterion_id: c.expected for c in key.criteria} | {"CPAP-07": M}
    h = metrics.headline([key], {key.case_id: pred}, cpap_checklist.case_logic)
    not_met = sum(c.expected != M for c in key.criteria)
    assert h["false_met_rate"] == 1 / not_met
    assert h["case_accuracy"] == 0.0  # predicted complete, truly incomplete
    pc = metrics.per_criterion([key], {key.case_id: pred})
    assert pc["CPAP-07"]["confusion"]["missing"]["met"] == 1
    assert metrics.by_hard_case([key], {key.case_id: pred}) == {}


def test_regex_baseline_on_clean_and_hard_cases(cpap_checklist: Checklist) -> None:
    docs, key = _case(cpap_checklist, Design(profile="complete_ahi15", route="A"))
    assert predict(docs, cpap_checklist) == {c.criterion_id: c.expected for c in key.criteria}
    docs, key = _case(cpap_checklist, Design(profile="p05_negation", route="neg"), 2)
    assert predict(docs, cpap_checklist)["CPAP-05"] is M  # naive: negation not handled
    docs, _ = _case(cpap_checklist, Design(profile="p07_3pct", p07="3pct"), 3)
    assert predict(docs, cpap_checklist)["CPAP-07"] is X
    docs, _ = _case(cpap_checklist, Design(profile="s", route="A", p06="short_fail"), 4)
    assert predict(docs, cpap_checklist)["CPAP-06"] is X
    docs, _ = _case(cpap_checklist, Design(profile="s", route="A", p06="short_ok"), 5)
    assert predict(docs, cpap_checklist)["CPAP-06"] is M
    docs, _ = _case(cpap_checklist, Design(profile="s", p06="ambiguous", messy=True), 6)
    assert predict(docs, cpap_checklist)["CPAP-06"] is X
