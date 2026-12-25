"""Field-level evaluation of an extraction run against the answer key.

Usage:
  uv run python -m priorauth_evals.field_eval --run runs/<run-id> --system <name> [--out <file>]

Definitions (also written into the output file):
- Unit: a (document, field) pair the extractor was asked about. Gold = the values the document
  states (answer-key mentions); predicted = values the extractor reported as found (after
  grounding).
- Normalized match: canonical values equal (numbers to 2 decimals, text case-insensitive; findings
  compare item and assertion). Precision, recall and F1 are micro-averaged over values.
- Exact match (dates, numbers, integers, text): the normalized value matches AND the extractor's raw
  value appears character for character inside a gold location's quote.
- Evidence quote correct: for a normalized match, the predicted quote is on a gold location's page
  and one quote contains the other within a 10% character error rate (whitespace-normalized).
- Exact P/R/F1 (same field types): a value counts only if it is an exact match.
- Correct "not found": a case-level field the answer key marks not_found and the run also reports
  not_found. "Missing evidence" restricts this to fields that a blocking criterion reads (a
  criterion whose expected verdict keeps the case incomplete, from the checklist's case logic) and
  that no document states: the evidence the case needs is missing.
- Unusable mentions (answer key cpap-ds-v3.1 on, ADR 027): a document refers to a field without a
  usable value. They are not values, so they are left out of value P/R/F1 and scored on their own:
  per (document, field) pair, a detection is a pair where the extractor reported "unusable";
  precision, recall and F1 over pairs, and the share of correct detections whose quote is correct
  (same rule as above, against the unusable mention's locations). Case level: "unusable detected" is
  the share of fields the answer key marks unusable that the run also reports unusable. Correct "not
  found" and missing evidence count only fields the answer key marks not_found, as before.
- Rendering: text_layer documents are read from their text layer and scanned documents by OCR (on
  dev, ingestion chose the method matching the rendering for every page; see ingest-quality).
- Answer-key version: the dataset version in the pack's dataset-manifest.json at scoring time
  (`dataset_version`); `run_dataset_version` is the dataset the run read its documents from. The
  documents are byte-identical across cpap-ds-v3 and v3.1, so a v3 run can be scored on v3.1 keys.
- Bootstrap: 95% intervals from 1000 resamples of cases (seed 20261122).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.policy.checklist import load_checklist
from priorauth.policy.fields import load_fieldset
from priorauth.rules.case_logic import blocking_criteria
from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.extraction import CaseExtraction
from priorauth.schemas.fields import FieldSet, FieldType
from priorauth.schemas.policy import Checklist
from priorauth_evals.textmatch import normalize, quote_found

EXACT_TYPES = (FieldType.DATE, FieldType.NUMBER, FieldType.INTEGER, FieldType.TEXT)
B = 1000
SEED = 20261122
EXAMPLES_PER_CATEGORY = 5


def value_key(value: Any, assertion: Any = None) -> str:
    if isinstance(value, float | int) and not isinstance(value, bool):
        key = f"{round(float(value), 2):.2f}"
    else:
        key = str(value).casefold()
    return f"{key}|{assertion}" if assertion else key


@dataclass
class Unit:
    """One requested (document, field) pair with its counts."""

    case_id: str
    doc_id: str
    doc_type: str
    rendering: str
    field_id: str
    exact_type: bool = False  # date, number, integer or text field
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tp_exact: int = 0
    exact_eligible: int = 0
    quote_ok: int = 0
    unusable_gold: bool = False
    unusable_pred: bool = False
    unusable_quote_ok: bool = False
    gold: list[str] = field(default_factory=list)
    pred: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    example: dict[str, Any] = field(default_factory=dict)


def _quote_ok(pred_page: int, pred_quote: str, locations: list[Any]) -> bool:
    pq = normalize(pred_quote)
    for loc in locations:
        if loc.page != pred_page:
            continue
        gq = normalize(loc.quote)
        if quote_found(gq, pq, 0.1) or quote_found(pq, gq, 0.1):
            return True
    return False


def score_case(key: CaseKey, run: CaseExtraction, fieldset: FieldSet) -> list[Unit]:
    rendering = {d.doc_id: d.rendering for d in key.documents}
    units = []
    for d in run.documents:
        for fid in d.fields_requested:
            ftype = fieldset.field(fid).type
            here = [m for m in key.field_mentions if m.doc_id == d.doc_id and m.field_id == fid]
            gold_m = [m for m in here if m.kind == "value"]
            gold_unusable = [m for m in here if m.kind == "unusable"]
            gold = {value_key(m.value, m.assertion): m for m in gold_m}
            vals = [v for v in d.values if v.field_id == fid]
            found = [v for v in vals if v.status == "found" and v.evidence is not None]
            unusable = [v for v in vals if v.status == "unusable" and v.evidence is not None]
            pred: dict[str, Any] = {}
            for v in found:
                pred.setdefault(value_key(v.value, v.assertion), v)
            u = Unit(key.case_id, d.doc_id, d.doc_type, rendering[d.doc_id], fid)
            u.exact_type = ftype in EXACT_TYPES
            u.gold, u.pred = sorted(gold), sorted(pred)
            u.unusable_gold, u.unusable_pred = bool(gold_unusable), bool(unusable)
            if gold_unusable and unusable:
                locs = [loc for m in gold_unusable for loc in m.locations]
                u.unusable_quote_ok = any(
                    _quote_ok(v.evidence.page, v.evidence.quote, locs)
                    for v in unusable
                    if v.evidence is not None
                )
            for k, v in pred.items():
                if k in gold:
                    u.tp += 1
                    m = gold[k]
                    assert v.evidence is not None
                    u.quote_ok += _quote_ok(v.evidence.page, v.evidence.quote, m.locations)
                    if ftype in EXACT_TYPES:
                        u.exact_eligible += 1
                        raw = normalize(v.raw or "")
                        u.tp_exact += bool(raw) and any(
                            raw in normalize(loc.quote) for loc in m.locations
                        )
                else:
                    u.fp += 1
            u.fn = sum(1 for k in gold if k not in pred)
            flags = sorted({fl for v in vals for fl in v.flags})
            if u.fn:
                if any(k not in gold for k in pred) and gold:
                    u.categories.append("wrong_value")
                elif flags and any(f != "page_corrected" for f in flags):
                    u.categories += [f"missed_rejected:{f}" for f in flags if f != "page_corrected"]
                else:
                    u.categories.append("missed_not_reported")
            if u.fp and not gold:
                u.categories.append("spurious_value")
            elif u.fp and not u.fn:
                u.categories.append("extra_value")
            if u.unusable_gold and not u.unusable_pred:
                u.categories.append("unusable_missed")
            elif u.unusable_pred and not u.unusable_gold:
                u.categories.append("unusable_spurious")
            if u.categories:
                u.example = {
                    "case": key.case_id,
                    "doc": d.doc_id,
                    "rendering": u.rendering,
                    "field": fid,
                    "gold": u.gold,
                    "pred": u.pred,
                    "pred_raw": [v.raw for v in vals if v.raw],
                    "pred_quotes": [v.evidence.quote for v in found if v.evidence],
                    "gold_unusable_quotes": [
                        loc.quote for m in gold_unusable for loc in m.locations
                    ],
                    "pred_unusable_quotes": [v.evidence.quote for v in unusable if v.evidence],
                    "flags": flags,
                }
            units.append(u)
    return units


def _prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
    }


def _agg(units: list[Unit]) -> dict[str, Any]:
    tp, fp, fn = (sum(getattr(u, k) for u in units) for k in ("tp", "fp", "fn"))
    out = _prf(tp, fp, fn)
    ex_tp = sum(u.tp_exact for u in units)
    ex_el = sum(u.exact_eligible for u in units)
    out["exact_match_share_of_normalized_matches"] = round(ex_tp / ex_el, 4) if ex_el else None
    ex = [u for u in units if u.exact_type]
    inexact = sum(u.tp - u.tp_exact for u in ex)  # normalized but not exact: counts as wrong
    out["exact"] = _prf(
        sum(u.tp_exact for u in ex),
        sum(u.fp for u in ex) + inexact,
        sum(u.fn for u in ex) + inexact,
    )
    out["evidence_quote_correct_share"] = (
        round(sum(u.quote_ok for u in units) / tp, 4) if tp else None
    )
    det = _prf(
        sum(u.unusable_gold and u.unusable_pred for u in units),
        sum(u.unusable_pred and not u.unusable_gold for u in units),
        sum(u.unusable_gold and not u.unusable_pred for u in units),
    )
    det["quote_correct_share"] = (
        round(sum(u.unusable_quote_ok for u in units) / det["tp"], 4) if det["tp"] else None
    )
    out["unusable_detection"] = det
    out["pairs"] = len(units)
    out["pairs_gold_empty_and_pred_empty"] = sum(1 for u in units if not u.gold and not u.pred)
    return out


def needed_fields(key: CaseKey, checklist: Checklist) -> set[str]:
    """Fields read by the criteria that keep this case incomplete (empty for complete cases)."""
    verdicts = {c.criterion_id: c.expected for c in key.criteria}
    blocking = set(blocking_criteria(checklist.case_logic, verdicts))
    return {fid for c in checklist.criteria if c.id in blocking for fid in c.fields}


def case_level(
    key: CaseKey, run: CaseExtraction, needed: set[str]
) -> dict[str, list[tuple[str, bool]]]:
    out: dict[str, list[tuple[str, bool]]] = defaultdict(list)
    for a in key.field_answers:
        r = run.field(a.field_id)
        same = a.status == r.status and {value_key(v) for v in a.values} == {
            value_key(v) for v in r.values
        }
        out["field_correct"].append((a.field_id, same))
        if a.status == "not_found":
            out["not_found_correct"].append((a.field_id, r.status == "not_found"))
            if a.field_id in needed:
                out["missing_evidence_not_found_correct"].append(
                    (a.field_id, r.status == "not_found")
                )
        if a.status == "conflicting":
            out["conflict_detected"].append((a.field_id, same))
        if a.status == "unusable":
            out["unusable_detected"].append((a.field_id, r.status == "unusable"))
    return out


def _rate(pairs: list[tuple[str, bool]]) -> dict[str, float | int | None]:
    return {
        "n": len(pairs),
        "rate": round(sum(ok for _, ok in pairs) / len(pairs), 4) if pairs else None,
    }


def _ci(values: list[float]) -> list[float]:
    s = sorted(values)
    return [round(s[int(0.025 * len(s))], 4), round(s[min(len(s) - 1, int(0.975 * len(s)))], 4)]


def evaluate(run_dir: Path, system: str) -> dict[str, Any]:
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    pack_dir = load_settings().pack_dir(meta["pack"])
    fieldset = load_fieldset(pack_dir / "extraction" / "fields.yaml")
    checklist = load_checklist(pack_dir / "checklist.json")
    manifest = json.loads((pack_dir / "dataset" / "dataset-manifest.json").read_text("utf-8"))
    keys = {
        cid: CaseKey.model_validate_json(
            (pack_dir / "dataset" / "answer_keys" / f"{cid}.json").read_text("utf-8")
        )
        for cid in meta["cases"]
    }
    runs = {
        cid: CaseExtraction.model_validate_json((run_dir / f"{cid}.json").read_text("utf-8"))
        for cid in meta["cases"]
    }
    per_case = {cid: score_case(keys[cid], runs[cid], fieldset) for cid in meta["cases"]}
    per_case_lvl = {
        cid: case_level(keys[cid], runs[cid], needed_fields(keys[cid], checklist))
        for cid in meta["cases"]
    }
    units = [u for us in per_case.values() for u in us]

    def by(attr: str) -> dict[str, Any]:
        groups: dict[str, list[Unit]] = defaultdict(list)
        for u in units:
            groups[getattr(u, attr)].append(u)
        return {k: _agg(v) for k, v in sorted(groups.items())}

    rng = random.Random(SEED)
    ids = list(meta["cases"])
    boot: dict[str, list[float]] = defaultdict(list)
    for _ in range(B):
        sample = [rng.choice(ids) for _ in ids]
        us = [u for cid in sample for u in per_case[cid]]
        a = _agg(us)
        for k in ("precision", "recall", "f1"):
            boot[k].append(float(a[k]))
        if a["evidence_quote_correct_share"] is not None:
            boot["evidence_quote_correct_share"].append(float(a["evidence_quote_correct_share"]))
        if a["unusable_detection"]["tp"] + a["unusable_detection"]["fn"]:
            boot["unusable_detection_recall"].append(float(a["unusable_detection"]["recall"]))
        for k in ("field_correct", "not_found_correct", "missing_evidence_not_found_correct"):
            pairs = [p for cid in sample for p in per_case_lvl[cid][k]]
            if pairs:
                boot[k].append(sum(ok for _, ok in pairs) / len(pairs))

    lvl: dict[str, list[tuple[str, bool]]] = defaultdict(list)
    for d in per_case_lvl.values():
        for k, v in d.items():
            lvl[k] += v
    categories: Counter[str] = Counter()
    by_render_cat: dict[str, Counter[str]] = defaultdict(Counter)
    examples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for u in units:
        for c in u.categories:
            categories[c] += 1
            by_render_cat[u.rendering][c] += 1
            if len(examples[c]) < EXAMPLES_PER_CATEGORY:
                examples[c].append(u.example)
    return {
        "run": {
            "system": system,
            "run_id": meta["run_id"],
            "evaluated": dt.date.today().isoformat(),
            "pack": meta["pack"],
            "dataset_version": manifest["dataset_version"],
            "run_dataset_version": meta["dataset_version"],
            "answer_keys_sha256": manifest["answer_keys_sha256"],
            "split": meta["split"],
            "milestone": meta.get("milestone"),
            "cases": len(meta["cases"]),
            "model": meta.get("model"),
            "model_digest": meta.get("model_digest"),
            "prompt_version": meta.get("prompt_version"),
            "fieldset_version": meta.get("fieldset_version"),
            "ocr_engine": meta.get("ocr_engine"),
            "output_schema_version": meta.get("output_schema_version", 1),
        },
        "definitions": __doc__.split("Definitions (also written into the output file):")[1].strip(),
        "headline": {
            **_agg(units),
            "case_field_correct": _rate(lvl["field_correct"]),
            "not_found_correct": _rate(lvl["not_found_correct"]),
            "missing_evidence_not_found_correct": _rate(lvl["missing_evidence_not_found_correct"]),
            "conflict_detected": _rate(lvl["conflict_detected"]),
            "unusable_detected": _rate(lvl["unusable_detected"]),
        },
        "ci95": {k: _ci(v) for k, v in sorted(boot.items())},
        "by_field": by("field_id"),
        "by_doc_type": by("doc_type"),
        "by_rendering": by("rendering"),
        "missing_evidence_not_found_by_field": {
            fid: _rate([p for p in lvl["missing_evidence_not_found_correct"] if p[0] == fid])
            for fid in sorted({p[0] for p in lvl["missing_evidence_not_found_correct"]})
        },
        "error_categories": dict(categories.most_common()),
        "error_categories_by_rendering": {
            k: dict(v.most_common()) for k, v in sorted(by_render_cat.items())
        },
        "error_examples": dict(examples),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--system", required=True)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    report = evaluate(args.run, args.system)
    r = report["run"]
    out = args.out or (
        PROJECT_ROOT
        / "evals"
        / "results"
        / r["pack"].replace("/", "-")
        / f"field-eval-{r['split']}-{args.system}-{r['dataset_version']}.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    h = report["headline"]
    keys = (
        "precision",
        "recall",
        "f1",
        "evidence_quote_correct_share",
        "exact_match_share_of_normalized_matches",
        "case_field_correct",
        "not_found_correct",
        "missing_evidence_not_found_correct",
        "unusable_detected",
    )
    print({k: h[k] for k in keys})
    print("unusable detection", h["unusable_detection"])
    print("CI", report["ci95"])
    print("errors", report["error_categories"])
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
