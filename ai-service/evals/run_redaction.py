"""Redaction eval on the synthetic charts (PLAN.md Phase 3): recall and precision per entity type.

The charts (`evals/generators/charts.py`) plant fake PHI at recorded positions on each page. Every
page text is redacted with `app/redaction.py`:
- recall, per planted entity type: share of planted spans fully covered by redacted spans
  (of any type: what matters is that the value does not reach the model);
- precision, per redacted entity type: share of redacted spans that overlap a planted span. The
  charts contain no other names, dates or IDs, so anything else redacted is a false positive.
Leaked values and false positives are listed. Iteration uses dev only; the test split is run once
(a second run needs --force) against targets committed first (`evals/targets.yaml`, milestone
`phase3_redaction`). Local, no model calls.

    uv run python -m evals.run_redaction --split dev
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from app.redaction import ENTITIES, SCORE_THRESHOLD, SPACY_MODEL, find_phi
from evals.charts import ChartCase
from evals.generators.charts import DEFAULT_SEED, generate, verify
from evals.run_eval import TARGETS, milestone_targets

RESULTS = Path(__file__).resolve().parent / "results" / "redaction"
MILESTONE = "phase3_redaction"


def _rate(hit: int, total: int) -> float | None:
    return round(hit / total, 4) if total else None


def score(cases: list[ChartCase]) -> dict[str, Any]:
    planted: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # entity -> [covered, total]
    predicted: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # entity -> [true, total]
    leaks: list[dict[str, Any]] = []
    false_positives: list[dict[str, Any]] = []
    pages = 0
    for case in cases:
        for doc in case.documents:
            for page_no, text in enumerate(doc.page_texts, start=1):
                pages += 1
                gold = [p for p in case.phi if (p.doc_id, p.page) == (doc.doc_id, page_no)]
                found = find_phi(text)
                for p in gold:
                    covered = _covered(p.start, p.end, [(r.start, r.end) for r in found])
                    planted[p.entity][0] += covered
                    planted[p.entity][1] += 1
                    if not covered:
                        leaks.append({"doc_id": doc.doc_id, "entity": p.entity, "text": p.text})
                for r in found:
                    hit = any(r.start < p.end and p.start < r.end for p in gold)
                    predicted[r.entity_type][0] += hit
                    predicted[r.entity_type][1] += 1
                    if not hit:
                        false_positives.append(
                            {
                                "doc_id": doc.doc_id,
                                "entity": r.entity_type,
                                "text": text[r.start : r.end],
                            }
                        )
    all_planted = [sum(v[i] for v in planted.values()) for i in (0, 1)]
    all_predicted = [sum(v[i] for v in predicted.values()) for i in (0, 1)]
    return {
        "pages": pages,
        "recall": _rate(*all_planted),
        "precision": _rate(*all_predicted),
        "planted": all_planted[1],
        "leaked": all_planted[1] - all_planted[0],
        "redacted": all_predicted[1],
        "recall_by_entity": {
            e: {"covered": c, "total": t, "recall": _rate(c, t)}
            for e, (c, t) in sorted(planted.items())
        },
        "precision_by_entity": {
            e: {"true": c, "total": t, "precision": _rate(c, t)}
            for e, (c, t) in sorted(predicted.items())
        },
        "leaks": leaks,
        "false_positives": false_positives,
    }


def _covered(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    """Every non-space character of [start, end) lies inside some span."""
    inside = [False] * (end - start)
    for s, e in spans:
        for i in range(max(s, start), min(e, end)):
            inside[i - start] = True
    return all(inside)


def check_targets(result: dict[str, Any], targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for t in targets:
        entity = t.get("entity")
        value = (
            result["recall_by_entity"].get(entity, {}).get("recall")
            if entity
            else result[t["metric"]]
        )
        out.append({**t, "value": value, "met": value is not None and value >= t["min"]})
    return out


def run(split: str) -> dict[str, Any]:
    verify()
    cases = [c for c in generate(DEFAULT_SEED) if c.split == split]
    result: dict[str, Any] = {
        "run": {
            "date": date.today().isoformat(),
            "split": split,
            "charts": len(cases),
            "spacy_model": SPACY_MODEL,
            "entities": list(ENTITIES),
            "score_threshold": SCORE_THRESHOLD,
        },
        **score(cases),
    }
    if split == "test":
        t = milestone_targets(TARGETS, MILESTONE)
        result["targets"] = {
            "file": t["file"],
            "sha256": t["sha256"],
            "results": check_targets(result, t["targets"]),
        }
    return result


def to_markdown(r: dict[str, Any]) -> str:
    run, covered = r["run"], r["planted"] - r["leaked"]
    lines = [
        f"# Redaction eval, {run['split']} ({run['charts']} charts, {r['pages']} pages)",
        "",
        f"Recall {r['recall']} ({covered}/{r['planted']} planted spans covered), "
        f"precision {r['precision']} ({r['redacted']} redacted spans). "
        f"spaCy `{run['spacy_model']}`.",
        "",
        "| planted entity | covered | recall |",
        "|---|---|---|",
        *(
            f"| {e} | {v['covered']}/{v['total']} | {v['recall']} |"
            for e, v in r["recall_by_entity"].items()
        ),
        "",
        "| redacted entity | true | precision |",
        "|---|---|---|",
        *(
            f"| {e} | {v['true']}/{v['total']} | {v['precision']} |"
            for e, v in r["precision_by_entity"].items()
        ),
        "",
        f"Leaks: {len(r['leaks'])}. False positives: {len(r['false_positives'])}.",
    ]
    lines += [f"- leak: {x['entity']} `{x['text']}` ({x['doc_id']})" for x in r["leaks"]]
    lines += [
        f"- false positive: {x['entity']} `{x['text']}` ({x['doc_id']})"
        for x in r["false_positives"]
    ]
    if "targets" in r:
        lines += ["", "| target | min | value | met |", "|---|---|---|---|"]
        lines += [
            f"| {t.get('entity') or t['metric']} | {t['min']} | {t['value']} | "
            f"{'yes' if t['met'] else 'no'} |"
            for t in r["targets"]["results"]
        ]
    return "\n".join(lines) + "\n"


def write(result: dict[str, Any]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    base = RESULTS / f"{result['run']['date']}_redaction_charts-{result['run']['split']}"
    base.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    base.with_suffix(".md").write_text(to_markdown(result), encoding="utf-8")
    return base.with_suffix(".json")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Redaction eval on the synthetic charts.")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--force", action="store_true", help="allow a second test run")
    parser.add_argument("--no-write", action="store_true", help="print only")
    args = parser.parse_args(argv)
    if args.split == "test" and any(RESULTS.glob("*_charts-test.json")) and not args.force:
        raise SystemExit("the test split has been run already; a second run needs --force")
    result = run(args.split)
    print(to_markdown(result))
    if not args.no_write:
        print(write(result))


if __name__ == "__main__":
    main()
