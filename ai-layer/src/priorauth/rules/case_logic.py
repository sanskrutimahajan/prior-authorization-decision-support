"""Combine criterion verdicts into a case result. Only 'met' counts as satisfied."""

from __future__ import annotations

from collections.abc import Mapping

from priorauth.schemas.evidence import CaseResult, Verdict
from priorauth.schemas.policy import LogicNode


def evaluate(node: LogicNode, verdicts: Mapping[str, Verdict]) -> bool:
    """True when the expression is satisfied. 'unclear' and 'missing' both count as not met."""
    results: list[bool] = []
    for arg in node.args:
        if isinstance(arg, str):
            if arg not in verdicts:
                raise KeyError(f"no verdict for criterion {arg}")
            results.append(verdicts[arg] is Verdict.MET)
        else:
            results.append(evaluate(arg, verdicts))
    return all(results) if node.op == "and" else any(results)


def blocking_criteria(node: LogicNode, verdicts: Mapping[str, Verdict]) -> list[str]:
    """Criteria whose verdict keeps the expression from being satisfied (empty when satisfied).

    For an unsatisfied OR group every non-met member is reported, since any one of them
    would fix it.
    """
    if evaluate(node, verdicts):
        return []
    blocking: list[str] = []
    for arg in node.args:
        if isinstance(arg, str):
            if verdicts[arg] is not Verdict.MET:
                blocking.append(arg)
        else:
            blocking.extend(blocking_criteria(arg, verdicts))
    return blocking


def decide_case(node: LogicNode, verdicts: Mapping[str, Verdict]) -> tuple[CaseResult, list[str]]:
    blocking = blocking_criteria(node, verdicts)
    return (CaseResult.INCOMPLETE if blocking else CaseResult.COMPLETE), blocking
