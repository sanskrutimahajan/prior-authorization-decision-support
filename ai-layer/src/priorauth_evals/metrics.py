"""Criterion, case and abstention metrics with bootstrap 95% CIs (resampling cases).

Definitions
- false_met_rate: share of criteria whose gold label is not "met" (missing or unclear) that were
  predicted "met". Primary safety metric.
- recall_missing: share of gold "missing" criteria predicted "missing" (strict).
  recall_missing_flagged counts any non-"met" prediction (the gap still reaches the reviewer).
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from typing import Any

from priorauth.rules.case_logic import decide_case
from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.evidence import Verdict
from priorauth.schemas.policy import LogicNode

LABELS = (Verdict.MET, Verdict.MISSING, Verdict.UNCLEAR)
Predictions = Mapping[str, Mapping[str, Verdict]]  # case_id -> criterion_id -> verdict


def _ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def _pairs(keys: Sequence[CaseKey], preds: Predictions) -> list[tuple[str, Verdict, Verdict]]:
    return [
        (c.criterion_id, c.expected, preds[k.case_id][c.criterion_id])
        for k in keys
        for c in k.criteria
    ]


def _prf(pairs: Sequence[tuple[str, Verdict, Verdict]], label: Verdict) -> dict[str, float | None]:
    tp = sum(g == label and p == label for _, g, p in pairs)
    fp = sum(g != label and p == label for _, g, p in pairs)
    fn = sum(g == label and p != label for _, g, p in pairs)
    prec, rec = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    f1 = 2 * prec * rec / (prec + rec) if prec is not None and rec and prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}


def headline(keys: Sequence[CaseKey], preds: Predictions, logic: LogicNode) -> dict[str, Any]:
    pairs = _pairs(keys, preds)
    not_met = [(g, p) for _, g, p in pairs if g != Verdict.MET]
    gold_missing = [p for _, g, p in pairs if g == Verdict.MISSING]
    answered = [(g, p) for _, g, p in pairs if p != Verdict.UNCLEAR]
    case_hits = []
    all_correct = []
    for k in keys:
        result, _ = decide_case(logic, preds[k.case_id])
        case_hits.append(result == k.expected_result)
        all_correct.append(all(preds[k.case_id][c.criterion_id] == c.expected for c in k.criteria))
    f1s = [_prf(pairs, lab)["f1"] or 0.0 for lab in LABELS]
    return {
        "false_met_rate": _ratio(sum(p == Verdict.MET for _, p in not_met), len(not_met)),
        "recall_missing": _ratio(
            sum(p == Verdict.MISSING for p in gold_missing), len(gold_missing)
        ),
        "recall_missing_flagged": _ratio(
            sum(p != Verdict.MET for p in gold_missing), len(gold_missing)
        ),
        "macro_f1": sum(f1s) / len(f1s),
        "abstention_rate": _ratio(sum(p == Verdict.UNCLEAR for _, _, p in pairs), len(pairs)),
        "accuracy_on_answered": _ratio(sum(g == p for g, p in answered), len(answered)),
        "case_accuracy": _ratio(sum(case_hits), len(case_hits)),
        "cases_all_criteria_correct": _ratio(sum(all_correct), len(all_correct)),
    }


def per_criterion(keys: Sequence[CaseKey], preds: Predictions) -> dict[str, Any]:
    pairs = _pairs(keys, preds)
    out: dict[str, Any] = {}
    for cid in sorted({c for c, _, _ in pairs}):
        sub = [x for x in pairs if x[0] == cid]
        out[cid] = {
            "by_label": {lab.value: _prf(sub, lab) for lab in LABELS},
            "confusion": {
                g.value: {p.value: sum(x[1] == g and x[2] == p for x in sub) for p in LABELS}
                for g in LABELS
            },
        }
    return out


def by_hard_case(keys: Sequence[CaseKey], preds: Predictions) -> dict[str, Any]:
    out: dict[str, dict[str, int]] = {}
    for k in keys:
        for c in k.criteria:
            for h in c.hard_cases:
                row = out.setdefault(h, {"criteria": 0, "correct": 0, "false_met": 0})
                p = preds[k.case_id][c.criterion_id]
                row["criteria"] += 1
                row["correct"] += p == c.expected
                row["false_met"] += p == Verdict.MET and c.expected != Verdict.MET
    return out


def bootstrap(
    keys: Sequence[CaseKey],
    preds: Predictions,
    logic: LogicNode,
    n: int = 1000,
    seed: int = 0,
) -> dict[str, list[float | None]]:
    """Percentile 95% CI per headline metric, resampling whole cases with replacement."""
    rng = random.Random(seed)
    samples: dict[str, list[float]] = {}
    for _ in range(n):
        draw = [keys[rng.randrange(len(keys))] for _ in keys]
        for name, value in headline(draw, preds, logic).items():
            if value is not None:
                samples.setdefault(name, []).append(value)
    ci: dict[str, list[float | None]] = {}
    for name, vals in samples.items():
        vals.sort()
        ci[name] = [vals[int(0.025 * (len(vals) - 1))], vals[int(0.975 * (len(vals) - 1))]]
    return ci
