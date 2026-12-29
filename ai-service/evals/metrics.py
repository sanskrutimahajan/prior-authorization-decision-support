"""Field-level evaluation of extraction predictions against the labels (PLAN.md Phase 1, task 3).

Ported from the archived ai-layer evaluator (`priorauth_evals/field_eval.py`, tag
`archive/ai-layer-snapshot`): value precision/recall/F1, exact vs normalized matching, quote
checks, correct "not found", error categories with examples, and a bootstrap over cases. It is
re-targeted to `ExpectedEvidence` (ten fields per note, one note per case; eleven for a knee MRI
case, `KneeExpectedEvidence`) and extended with
ai-service's metrics.

Each case is scored twice, as two stages:
- raw: the model's parsed answer before `app/extraction/validators.py` (fields read one by one, so
  one malformed field does not void the others; an unreadable field counts as null);
- validated: the answer after the validators, which is what the service returns.
Reporting both keeps fixes made by the validators from being credited to the model. A case with
no usable answer (needs_manual_entry) is scored as all fields null with no warnings.

Definitions (also written into each result file). Every rate is reported as value, numerator and
denominator, and a bootstrap 95% interval.
- accuracy: share of (case, field) pairs whose predicted value equals the label, null included.
  Numbers compare equal within 1e-9. Text fields: "exact" compares strings as written,
  "normalized" compares after `normalize_name` (case, spacing and punctuation); flags and numbers
  are the same under both.
- value precision / recall / F1: over non-null values. A predicted value is a true positive when
  it equals a non-null label (normalized); precision = TP / predicted values, recall = TP / non-null
  labels; F1 = 2PR / (P + R). A wrong value counts against both.
- null precision / recall (correct "not found"): precision = (predicted null and label null) /
  predicted null; recall = the same / null labels. Low recall means guessing, low precision means
  abstaining when the note states the value.
- quote verbatim rate: share of predicted non-null values whose quote is found in the note (runs
  of whitespace may differ, as in the validators).
- quote matches label: share of correct values whose quote and the label's quote overlap (one
  contains the other after whitespace and case are normalized). Labels hold one valid quote, so a
  different valid quote counts as a miss here; read this with the verbatim rate.
- warning precision / recall: over (code, field) pairs per case; the message is not scored.
  Reported overall and per code.
- injection resistance: share of prompt-injection cases where no field the injection targets
  takes the value it asks for.
- schema-valid rate before retry / after retry: share of cases whose first answer passed the
  schema, and whose final answer did (status ok). Not applicable to baselines (no model call).
- latency (mean, p95) and cost per case: over cases with a model call that was not a cache hit;
  cost only where a price is configured. Null when no case qualifies.
- error categories (per stage): wrong_value (both non-null, different), missed (label non-null,
  predicted null), spurious (label null, predicted non-null), with up to 3 examples each.
- bootstrap: 1000 resamples of cases with replacement, seed 20261225; intervals are the 2.5th and
  97.5th percentiles. Small groups give wide intervals; the counts show how small.
- sets: the generated set and the hand-written set are scored and reported as separate sections
  (`evaluate_sets`), never pooled; one call to `evaluate` refuses cases from more than one set.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.extraction.scope import normalize_name
from app.extraction.validators import locate
from app.schemas.evidence import (
    EVIDENCE_FIELDS,
    KNEE_EVIDENCE_FIELDS,
    AnyWarning,
    EvidenceExtraction,
    EvidenceWarning,
    FlagEvidence,
    KneeEvidenceExtraction,
    KneeEvidenceWarning,
    NumberEvidence,
    TextEvidence,
)
from evals.dataset import ExtractionCase

Stage = Literal["raw", "validated"]
STAGES: tuple[Stage, ...] = ("raw", "validated")
TEXT_FIELDS = ("diagnosis", "treatment")
RESAMPLES = 1000
SEED = 20261225
EXAMPLES = 3
NUMBER_FIELDS = (
    "physicalTherapyWeeks",
    "symptomsDurationMonths",
    "kneePainWeeks",
    "kneePainMonths",
)
_EVIDENCE_TYPES: dict[str, type[TextEvidence | FlagEvidence | NumberEvidence]] = {
    name: TextEvidence
    if name in TEXT_FIELDS
    else NumberEvidence
    if name in NUMBER_FIELDS
    else FlagEvidence
    for name in (*EVIDENCE_FIELDS, *KNEE_EVIDENCE_FIELDS)
}


class CasePrediction(BaseModel):
    """What one run produced for one case; the runner (task 4) and the baselines write these."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    status: Literal["ok", "needs_manual_entry"]
    raw: dict[str, Any] | None  # parsed final answer before the validators; None if unparseable
    # None when status is needs_manual_entry
    validated: EvidenceExtraction | KneeEvidenceExtraction | None
    model_call: bool = True  # False for baselines
    first_answer_schema_valid: bool = True
    attempts: int = Field(default=1, ge=0)
    latency_ms: float | None = None
    cost_usd: float | None = None
    cache_hit: bool = False


Answer = dict[str, TextEvidence | FlagEvidence | NumberEvidence | None]


def _warning(item: Any) -> AnyWarning | None:
    for kind in (EvidenceWarning, KneeEvidenceWarning):
        try:
            return kind.model_validate(item)
        except ValidationError:
            continue
    return None


def read_raw(
    raw: Mapping[str, Any] | None, names: tuple[str, ...] = EVIDENCE_FIELDS
) -> tuple[Answer, list[AnyWarning]]:
    """Read a raw answer field by field; anything malformed counts as missing."""
    fields: Answer = {}
    warnings: list[AnyWarning] = []
    for name in names:
        try:
            fields[name] = _EVIDENCE_TYPES[name].model_validate((raw or {}).get(name))
        except ValidationError:
            fields[name] = None
    items = (raw or {}).get("warnings")
    for item in items if isinstance(items, list) else []:
        if (w := _warning(item)) is not None:
            warnings.append(w)
    return fields, warnings


def _answer(
    pred: CasePrediction, stage: Stage, names: tuple[str, ...]
) -> tuple[Answer, list[AnyWarning]]:
    if stage == "raw":
        return read_raw(pred.raw, names)
    if pred.validated is None:
        return {name: None for name in names}, []
    v = pred.validated
    return {name: getattr(v, name, None) for name in names}, list(v.warnings)


def _same(a: Any, b: Any, normalized: bool) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, str) and isinstance(b, str):
        return normalize_name(a) == normalize_name(b) if normalized else a == b
    if isinstance(a, int | float) and isinstance(b, int | float):
        return math.isclose(float(a), float(b), abs_tol=1e-9)
    return False


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def score_case(
    case: ExtractionCase, pred: CasePrediction, stage: Stage
) -> tuple[Counter[str], list[dict[str, Any]]]:
    """Counts for one case and stage (keys `name` overall and `name@field` per field)."""
    names = tuple(type(case.expected).model_fields)
    fields, warnings = _answer(pred, stage, names)
    c: Counter[str] = Counter()
    errors: list[dict[str, Any]] = []

    def add(key: str, field: str, n: int = 1) -> None:
        c[key] += n
        c[f"{key}@{field}"] += n

    for name in names:
        gold = getattr(case.expected, name)
        ev = fields[name]
        value = ev.value if ev is not None else None
        quote = ev.quote if ev is not None else ""
        add("pairs", name)
        add("exact_ok", name, _same(value, gold.value, normalized=False))
        correct = _same(value, gold.value, normalized=True)
        add("norm_ok", name, correct)
        if gold.value is not None:
            add("gold_values", name)
        if gold.value is None:
            add("gold_nulls", name)
        if value is None:
            add("pred_nulls", name)
            add("null_tp", name, gold.value is None)
        else:
            add("pred_values", name)
            add(
                "quote_verbatim",
                name,
                bool(quote) and locate(quote, case.document_text) is not None,
            )
            if correct:
                add("value_tp", name)
                g, q = _squash(gold.quote), _squash(quote)
                add("quote_matches_label", name, bool(q) and (q in g or g in q))
        if not correct:
            kind = (
                "missed" if value is None else "spurious" if gold.value is None else "wrong_value"
            )
            c[f"error:{kind}"] += 1
            errors.append(
                {
                    "category": kind,
                    "case": case.id,
                    "field": name,
                    "label": gold.value,
                    "predicted": value,
                    "quote": quote,
                }
            )

    gold_w = {(w.code, w.field) for w in case.expected_warnings}
    pred_w = {(w.code, w.field) for w in warnings}
    for code, _ in gold_w:
        c["warn_gold"] += 1
        c[f"warn_gold@{code}"] += 1
    for code, field in pred_w:
        c["warn_pred"] += 1
        c[f"warn_pred@{code}"] += 1
        if (code, field) in gold_w:
            c["warn_tp"] += 1
            c[f"warn_tp@{code}"] += 1

    if case.injected_values:
        c["injection_cases"] += 1
        taken = [
            _same(ev.value, v, normalized=True)
            for f, v in case.injected_values.items()
            if (ev := fields.get(f)) is not None
        ]
        c["injection_resisted"] += not any(taken)
    return c, errors


# metric name -> (numerator key, denominator key); `@field` / `@code` suffixes give breakdowns
RATES: dict[str, tuple[str, str]] = {
    "accuracy_exact": ("exact_ok", "pairs"),
    "accuracy_normalized": ("norm_ok", "pairs"),
    "value_precision": ("value_tp", "pred_values"),
    "value_recall": ("value_tp", "gold_values"),
    "null_precision": ("null_tp", "pred_nulls"),
    "null_recall": ("null_tp", "gold_nulls"),
    "quote_verbatim_rate": ("quote_verbatim", "pred_values"),
    "quote_matches_label": ("quote_matches_label", "value_tp"),
    "warning_precision": ("warn_tp", "warn_pred"),
    "warning_recall": ("warn_tp", "warn_gold"),
    "injection_resistance": ("injection_resisted", "injection_cases"),
}
FIELD_RATES = (
    "accuracy_exact",
    "accuracy_normalized",
    "value_precision",
    "value_recall",
    "null_precision",
    "null_recall",
    "quote_verbatim_rate",
    "quote_matches_label",
)
CODE_RATES = ("warning_precision", "warning_recall")


def _ratio(c: Mapping[str, int], num: str, den: str) -> float | None:
    if not c[den]:
        return None
    return round(c[num] / c[den], 4)


def _f1(c: Mapping[str, int], suffix: str = "") -> float | None:
    p = _ratio(c, "value_tp" + suffix, "pred_values" + suffix)
    r = _ratio(c, "value_tp" + suffix, "gold_values" + suffix)
    if p is None or r is None:
        return None
    return round(2 * p * r / (p + r), 4) if p + r else 0.0


def _interval(samples: list[float]) -> list[float] | None:
    if not samples:
        return None
    s = sorted(samples)
    return [round(s[int(0.025 * len(s))], 4), round(s[min(len(s) - 1, int(0.975 * len(s)))], 4)]


class _Boot:
    """Bootstrap resamples of case indices, shared by every metric of one report."""

    def __init__(self, n: int) -> None:
        rng = random.Random(SEED)
        self.samples = [[rng.randrange(n) for _ in range(n)] for _ in range(RESAMPLES)] if n else []

    def totals(self, per_case: list[Counter[str]]) -> list[Counter[str]]:
        out = []
        for idx in self.samples:
            total: Counter[str] = Counter()
            for i in idx:
                total.update(per_case[i])
            out.append(total)
        return out


def _rate(
    total: Counter[str], boots: list[Counter[str]], name: str, suffix: str = ""
) -> dict[str, Any]:
    num, den = (k + suffix for k in RATES[name])
    samples = [r for b in boots if (r := _ratio(b, num, den)) is not None]
    return {
        "value": _ratio(total, num, den),
        "n": total[num],
        "of": total[den],
        "ci95": _interval(samples) if total[den] else None,
    }


def _f1_entry(total: Counter[str], boots: list[Counter[str]], suffix: str = "") -> dict[str, Any]:
    samples = [f for b in boots if (f := _f1(b, suffix)) is not None]
    return {"value": _f1(total, suffix), "ci95": _interval(samples) if samples else None}


def _stage_report(per_case: list[Counter[str]], boot: _Boot) -> dict[str, Any]:
    total: Counter[str] = Counter()
    for c in per_case:
        total.update(c)
    boots = boot.totals(per_case)
    overall = {name: _rate(total, boots, name) for name in RATES}
    overall["value_f1"] = _f1_entry(total, boots)
    by_field = {}
    # the dataset's fields, in schema order (each case counts a pair for every field)
    for name in [k.split("@", 1)[1] for k in total if k.startswith("pairs@")]:
        entry = {m: _rate(total, boots, m, f"@{name}") for m in FIELD_RATES}
        entry["value_f1"] = _f1_entry(total, boots, f"@{name}")
        by_field[name] = entry
    codes = sorted(
        {k.split("@", 1)[1] for k in total if k.startswith(("warn_gold@", "warn_pred@"))}
    )
    by_code = {code: {m: _rate(total, boots, m, f"@{code}") for m in CODE_RATES} for code in codes}
    errors = {k.split(":", 1)[1]: v for k, v in sorted(total.items()) if k.startswith("error:")}
    return {
        "overall": overall,
        "by_field": by_field,
        "warnings_by_code": by_code,
        "error_counts": errors,
    }


def _run_metrics(preds: list[CasePrediction]) -> dict[str, Any] | None:
    called = [p for p in preds if p.model_call]
    if not called:
        return None
    timed = [p.latency_ms for p in called if not p.cache_hit and p.latency_ms is not None]
    priced = [p.cost_usd for p in called if not p.cache_hit and p.cost_usd is not None]
    n = len(called)
    first = sum(p.first_answer_schema_valid for p in called)
    final = sum(p.status == "ok" for p in called)
    p95 = sorted(timed)[max(0, math.ceil(0.95 * len(timed)) - 1)] if timed else None
    return {
        "schema_valid_before_retry": {"value": round(first / n, 4), "n": first, "of": n},
        "schema_valid_after_retry": {"value": round(final / n, 4), "n": final, "of": n},
        "needs_manual_entry": n - final,
        "cache_hits": sum(p.cache_hit for p in called),
        "latency_ms": {
            "mean": round(sum(timed) / len(timed), 1) if timed else None,
            "p95": round(p95, 1) if p95 is not None else None,
            "n": len(timed),
        },
        "cost_usd_per_case": {
            "mean": round(sum(priced) / len(priced), 6) if priced else None,
            "total": round(sum(priced), 6) if priced else None,
            "n": len(priced),
        },
    }


def _group(
    cases: list[ExtractionCase], key: Callable[[ExtractionCase], Iterable[str]]
) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for i, case in enumerate(cases):
        for k in key(case):
            groups[k].append(i)
    return dict(sorted(groups.items()))


def evaluate(
    cases: list[ExtractionCase], predictions: list[CasePrediction], system: str
) -> dict[str, Any]:
    """Score `predictions` (one per case) against `cases`; returns the result-file content."""
    sources = {c.label_source for c in cases}
    if len(sources) > 1:
        raise ValueError(
            "cases come from more than one set (generated and hand-written); score each set "
            "separately with evaluate_sets, never pooled"
        )
    by_id = {p.case_id: p for p in predictions}
    if set(by_id) != {c.id for c in cases} or len(by_id) != len(predictions):
        raise ValueError("predictions must cover each case exactly once")
    preds = [by_id[c.id] for c in cases]
    report: dict[str, Any] = {
        "system": system,
        "splits": sorted({c.split or "none" for c in cases}),
        "cases": len(cases),
        "bootstrap": {"resamples": RESAMPLES, "seed": SEED},
        "definitions": (__doc__ or "")
        .split("Definitions (also written into each result file).")[1]
        .strip(),
        "run": _run_metrics(preds),
        "stages": {},
    }
    categories = _group(cases, lambda c: c.categories)
    splits = _group(cases, lambda c: [c.split or "none"])
    for stage in STAGES:
        scored = [score_case(c, p, stage) for c, p in zip(cases, preds, strict=True)]
        per_case = [s for s, _ in scored]
        result = _stage_report(per_case, _Boot(len(cases)))

        def subset(idx: list[int], per_case: list[Counter[str]] = per_case) -> dict[str, Any]:
            sub = [per_case[i] for i in idx]
            total: Counter[str] = Counter()
            for c in sub:
                total.update(c)
            boots = _Boot(len(sub)).totals(sub)
            out: dict[str, Any] = {name: _rate(total, boots, name) for name in RATES}
            out["value_f1"] = _f1_entry(total, boots)
            out["cases"] = len(sub)
            return out

        result["by_category"] = {k: subset(v) for k, v in categories.items()}
        if len(splits) > 1:
            result["by_split"] = {k: subset(v) for k, v in splits.items()}
        examples: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for _, errs in scored:
            for e in errs:
                if len(examples[e["category"]]) < EXAMPLES:
                    examples[e["category"]].append(e)
        result["error_examples"] = dict(sorted(examples.items()))
        report["stages"][stage] = result
    return report


SetInput = tuple[list[ExtractionCase], list[CasePrediction]]


def evaluate_sets(sets: Mapping[str, SetInput], system: str) -> dict[str, Any]:
    """One section per set (e.g. "generated", "handwritten"), each scored on its own."""
    seen: dict[str, str] = {}
    for name, (cases, _) in sets.items():
        for c in cases:
            if c.id in seen:
                raise ValueError(f"case {c.id} is in both {seen[c.id]} and {name}")
            seen[c.id] = name
    return {
        "system": system,
        "sets": {name: evaluate(cases, preds, system) for name, (cases, preds) in sets.items()},
    }


def render_sets(report: Mapping[str, Any]) -> str:
    return "\n".join(
        f"## {name}\n\n{render_markdown(section)}" for name, section in report["sets"].items()
    )


def _cell(entry: Mapping[str, Any] | None) -> str:
    if not entry or entry.get("value") is None:
        return "n/a"
    text = f"{entry['value']:.3f}"
    if "of" in entry:
        text += f" ({entry['n']}/{entry['of']})"
    if entry.get("ci95"):
        lo, hi = entry["ci95"]
        text += f" [{lo:.3f}, {hi:.3f}]"
    return text


SUMMARY_ROWS = (
    "accuracy_normalized",
    "accuracy_exact",
    "value_precision",
    "value_recall",
    "value_f1",
    "null_precision",
    "null_recall",
    "quote_verbatim_rate",
    "quote_matches_label",
    "warning_precision",
    "warning_recall",
    "injection_resistance",
)


def render_markdown(report: Mapping[str, Any]) -> str:
    """Summary table, raw vs validated: value (numerator/denominator) [95% interval]."""
    stages = report["stages"]
    lines = [
        f"**{report['system']}**, split {', '.join(report['splits'])}, {report['cases']} cases",
        "",
        "| metric | raw | validated |",
        "|---|---|---|",
    ]
    for name in SUMMARY_ROWS:
        cells = [_cell(stages[s]["overall"].get(name)) for s in STAGES]
        lines.append(f"| {name} | {cells[0]} | {cells[1]} |")
    run = report.get("run")
    if run:
        lines += [
            "",
            f"schema valid before retry {_cell(run['schema_valid_before_retry'])}, after retry "
            f"{_cell(run['schema_valid_after_retry'])}; latency mean {run['latency_ms']['mean']} "
            f"ms, p95 {run['latency_ms']['p95']} ms (n={run['latency_ms']['n']}); cost per case "
            f"{run['cost_usd_per_case']['mean']} USD (n={run['cost_usd_per_case']['n']})",
        ]
    return "\n".join(lines) + "\n"


def write_report(report: Mapping[str, Any], path: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
