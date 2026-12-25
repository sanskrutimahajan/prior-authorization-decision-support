"""Score the regex baseline on a split and write a committed JSON summary.

Usage: uv run python -m priorauth_evals.run_baseline --split dev
The test split is refused unless --milestone is given (score test once per milestone, ADR 008).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
from collections import Counter
from pathlib import Path

from priorauth.config import PROJECT_ROOT
from priorauth.policy.checklist import load_checklist
from priorauth_datagen.paths import CHECKLIST_PATH, EVAL_RESULTS, PACK
from priorauth_evals import metrics
from priorauth_evals.baselines.regex_baseline import predict
from priorauth_evals.dataset import load_split, split_info


def git_commit() -> str:
    def run(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=PROJECT_ROOT, capture_output=True, text=True, check=False
        ).stdout.strip()

    head = run("rev-parse", "--short", "HEAD") or "unknown"
    return head + ("-dirty" if run("status", "--porcelain", "--", ".") else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--milestone", help="required to score the test split")
    ap.add_argument(
        "--out",
        type=Path,
        help="write the summary here instead of the committed evals/results file (e.g. to "
        "re-check the committed numbers without changing them)",
    )
    args = ap.parse_args()
    if args.split == "test" and not args.milestone:
        raise SystemExit("test split is scored once per milestone: pass --milestone")

    checklist = load_checklist(CHECKLIST_PATH)
    cases = load_split(args.split)
    preds = {c.case_id: predict(c.documents, checklist) for c in cases}
    keys = [c.key for c in cases]
    logic = checklist.case_logic
    now = dt.datetime.now(dt.UTC)
    info = split_info()
    summary = {
        "run": {
            "run_id": now.strftime("%Y-%m-%dT%H:%MZ") + "_regex",
            "system": "baseline-regex-v1",
            "pack": PACK,
            "git_commit": git_commit(),
            "model": None,
            "prompt_version": None,
            "checklist_version": checklist.checklist_version,
            "dataset_version": info["dataset_version"],
            "split": args.split,
            "split_answer_key_sha256": info["answer_key_sha256"][args.split],  # type: ignore[index]
            "milestone": args.milestone,
            "cases": len(cases),
        },
        "headline": metrics.headline(keys, preds, logic),
        "ci95": metrics.bootstrap(keys, preds, logic),
        "per_criterion": metrics.per_criterion(keys, preds),
        "hard_cases": metrics.by_hard_case(keys, preds),
        "prediction_counts": dict(Counter(v.value for p in preds.values() for v in p.values())),
        "notes": "Deterministic, so one run (no variance). Evidence metrics n/a (no quotes).",
    }
    out = args.out or EVAL_RESULTS / f"baseline-regex-{args.split}-{info['dataset_version']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    h, ci = summary["headline"], summary["ci95"]
    for name in ("false_met_rate", "recall_missing", "macro_f1", "case_accuracy"):
        lo, hi = ci[name]  # type: ignore[index]
        print(f"{name:22s} {h[name]:.3f}  [{lo:.3f}, {hi:.3f}]")  # type: ignore[index]
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
