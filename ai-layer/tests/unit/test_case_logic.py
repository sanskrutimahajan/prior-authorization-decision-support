"""Case AND/OR logic. Only 'met' satisfies a criterion."""

from __future__ import annotations

import pytest

from priorauth.rules.case_logic import blocking_criteria, decide_case, evaluate
from priorauth.schemas.evidence import CaseResult, Verdict
from priorauth.schemas.policy import Checklist, LogicNode

M, X, U = Verdict.MET, Verdict.MISSING, Verdict.UNCLEAR
BASE = ["CPAP-00", "CPAP-01", "CPAP-02", "CPAP-03", "CPAP-06", "CPAP-07"]


def verdicts(**overrides: Verdict) -> dict[str, Verdict]:
    v = {cid: M for cid in BASE} | {"CPAP-04": M, "CPAP-05": M}
    v.update({k.replace("_", "-"): val for k, val in overrides.items()})
    return v


def test_all_met_is_complete(cpap_checklist: Checklist) -> None:
    assert decide_case(cpap_checklist.case_logic, verdicts()) == (CaseResult.COMPLETE, [])


@pytest.mark.parametrize(("ahi15", "ahi5_14"), [(M, X), (X, M), (M, U), (U, M)])
def test_either_ahi_route_suffices(
    cpap_checklist: Checklist, ahi15: Verdict, ahi5_14: Verdict
) -> None:
    v = verdicts(CPAP_04=ahi15, CPAP_05=ahi5_14)
    assert decide_case(cpap_checklist.case_logic, v)[0] is CaseResult.COMPLETE


def test_neither_ahi_route_blocks_both(cpap_checklist: Checklist) -> None:
    v = verdicts(CPAP_04=X, CPAP_05=U)
    assert decide_case(cpap_checklist.case_logic, v) == (
        CaseResult.INCOMPLETE,
        ["CPAP-04", "CPAP-05"],
    )


@pytest.mark.parametrize("cid", BASE)
@pytest.mark.parametrize("bad", [X, U])
def test_any_required_not_met_is_incomplete(
    cpap_checklist: Checklist, cid: str, bad: Verdict
) -> None:
    v = verdicts() | {cid: bad}
    assert decide_case(cpap_checklist.case_logic, v) == (CaseResult.INCOMPLETE, [cid])


def test_unclear_never_counts_as_met() -> None:
    node = LogicNode(op="or", args=["A-01"])
    assert evaluate(node, {"A-01": U}) is False


def test_missing_verdict_raises() -> None:
    with pytest.raises(KeyError, match="A-02"):
        evaluate(LogicNode(op="and", args=["A-01", "A-02"]), {"A-01": M})


def test_blocking_reports_nested_and_inside_or() -> None:
    node = LogicNode(
        op="or",
        args=[LogicNode(op="and", args=["A-01", "A-02"]), "A-03"],
    )
    assert blocking_criteria(node, {"A-01": M, "A-02": X, "A-03": U}) == ["A-02", "A-03"]
    assert blocking_criteria(node, {"A-01": M, "A-02": M, "A-03": U}) == []
