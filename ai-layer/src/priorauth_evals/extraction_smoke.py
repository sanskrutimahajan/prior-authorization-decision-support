"""Sanity check of an extraction run against the answer key (smoke test, not the scored evaluation).

Usage: uv run python -m priorauth_evals.extraction_smoke --run runs/smoke-5c --out <file.json>
Counts, per requested (document, field): the same set of values as the answer key, a correct
"not found", a miss (gold has a value, the run has none) or a wrong value. Phase 4 replaces this
with the full field-level evaluation (precision, recall, F1, evidence quotes, breakdowns, CIs).
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.extraction import CaseExtraction


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    meta = json.loads((args.run / "run.json").read_text(encoding="utf-8"))
    keys = load_settings().pack_dir(meta["pack"]) / "dataset" / "answer_keys"
    outcome: Counter[str] = Counter()
    by_field: dict[str, Counter[str]] = {}
    by_render: dict[str, Counter[str]] = {}
    flags: Counter[str] = Counter()
    wrong: list[dict[str, Any]] = []
    for cid in meta["cases"]:
        run = CaseExtraction.model_validate_json((args.run / f"{cid}.json").read_text("utf-8"))
        key = CaseKey.model_validate_json((keys / f"{cid}.json").read_text("utf-8"))
        rendering = {d.doc_id: d.rendering for d in key.documents}
        for d in run.documents:
            for fid in d.fields_requested:
                gold = {
                    (str(m.value).casefold(), m.assertion)
                    for m in key.field_mentions
                    if m.doc_id == d.doc_id and m.field_id == fid
                }
                mine = [v for v in d.values if v.field_id == fid]
                pred = {(str(v.value).casefold(), v.assertion) for v in mine if v.status == "found"}
                flags.update(fl for v in mine for fl in v.flags)
                if gold == pred:
                    kind = "correct_value" if gold else "correct_not_found"
                elif not pred:
                    kind = "miss"
                else:
                    kind = "wrong_value"
                    wrong.append(
                        {
                            "case": cid,
                            "doc": d.doc_id,
                            "field": fid,
                            "gold": sorted(map(str, gold)),
                            "run": sorted(map(str, pred)),
                        }
                    )
                outcome[kind] += 1
                by_field.setdefault(fid, Counter())[kind] += 1
                by_render.setdefault(rendering[d.doc_id], Counter())[kind] += 1
    report = {
        "kind": "smoke check, not a scored evaluation",
        "run_id": meta["run_id"],
        "split": meta["split"],
        "cases": meta["cases"],
        "model": meta["model"],
        "model_digest": meta["model_digest"],
        "prompt_version": meta["prompt_version"],
        "document_field_pairs": sum(outcome.values()),
        "outcomes": dict(outcome),
        "by_rendering": {k: dict(v) for k, v in sorted(by_render.items())},
        "by_field": {k: dict(v) for k, v in sorted(by_field.items())},
        "rejection_flags": dict(flags),
        "wrong_values": wrong,
        "seconds_per_uncached_model_call": meta.get("seconds_per_uncached_model_call"),
        "timing_note": meta.get("timing_note"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("document_field_pairs", "outcomes", "by_rendering")}))
    print(f"wrote {args.out.relative_to(PROJECT_ROOT) if args.out.is_absolute() else args.out}")


if __name__ == "__main__":
    main()
