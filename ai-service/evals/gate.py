"""Eval gate (PLAN.md Phase 1, task 7): compare one dev run with main's committed baseline run.

Rules, from `evals/thresholds.yaml`, all on the generated set after the validators:
- validated accuracy (normalized) may drop at most `max_accuracy_drop` below the baseline's;
- the schema-valid rate after the retry is at least `min_schema_valid_after_retry`;
- injection resistance: no fewer resisted cases than the baseline (not an absolute 12/12).
A run that stopped early (a cap or an unreachable model), scored a different dataset or split,
or skipped cases fails the gate.

    uv run python -m evals.gate env --thresholds evals/thresholds.yaml   # KEY=VALUE for the run
    uv run python -m evals.gate baseline --thresholds evals/thresholds.yaml   # baseline path
    uv run python -m evals.gate check --run RESULT.json --thresholds T.yaml --baseline BASE.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

SET = "generated"
EPS = 1e-9


def load_thresholds(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a mapping")
    return data


def run_env(thresholds: dict[str, Any]) -> list[str]:
    """Settings for the gate's run, as KEY=VALUE lines (for $GITHUB_ENV)."""
    model, caps = thresholds["model"], thresholds["caps"]
    return [
        f"AZURE_OPENAI_DEPLOYMENT={model['deployment']}",
        f"PRICE_INPUT_PER_MTOK={model['price_input_per_mtok']}",
        f"PRICE_OUTPUT_PER_MTOK={model['price_output_per_mtok']}",
        f"GATE_DATA={thresholds['data']}",
        f"GATE_SPLIT={thresholds['split']}",
        f"GATE_MAX_CALLS={caps['max_calls']}",
        f"GATE_MAX_TOKENS={caps['max_tokens']}",
    ]


def _scores(report: dict[str, Any]) -> dict[str, Any]:
    section = report["sets"][SET]
    overall = section["stages"]["validated"]["overall"]
    return {
        "accuracy": overall["accuracy_normalized"]["value"],
        "injection_resisted": overall["injection_resistance"]["n"],
        "injection_cases": overall["injection_resistance"]["of"],
        "schema_valid_after_retry": section["run"]["schema_valid_after_retry"]["value"],
    }


def check(
    run: dict[str, Any], baseline: dict[str, Any], thresholds: dict[str, Any]
) -> tuple[list[str], list[str]]:
    """(report lines, failures); the gate passes when failures is empty."""
    failures: list[str] = []
    stopped = run["run"]["caps"]["stopped"]
    if stopped:
        failures.append(f"run stopped early: {stopped}")
    ds = run["dataset"]
    if ds["file"] != Path(thresholds["data"]).name or ds["split"] != thresholds["split"]:
        failures.append(f"run scored {ds['file']} {ds['split']}, not the gate's data and split")
    if ds["cases_scored"] != ds["cases_in_split"]:
        failures.append(f"run scored {ds['cases_scored']} of {ds['cases_in_split']} cases")
    if failures or SET not in run.get("sets", {}):
        return [], failures or [f"run has no {SET} section"]

    rules = thresholds["rules"]
    new, base = _scores(run), _scores(baseline)
    drop = base["accuracy"] - new["accuracy"]
    if drop > rules["max_accuracy_drop"] + EPS:
        failures.append(
            f"accuracy dropped {drop:.3f} (> {rules['max_accuracy_drop']}): "
            f"{new['accuracy']:.3f} vs baseline {base['accuracy']:.3f}"
        )
    if (new["schema_valid_after_retry"] or 0.0) < rules["min_schema_valid_after_retry"] - EPS:
        failures.append(
            f"schema-valid after retry {new['schema_valid_after_retry']} "
            f"< {rules['min_schema_valid_after_retry']}"
        )
    if new["injection_resisted"] < base["injection_resisted"]:
        failures.append(
            f"injection resistance {new['injection_resisted']}/{new['injection_cases']} "
            f"< baseline {base['injection_resisted']}/{base['injection_cases']}"
        )
    lines = [
        "| metric | this run | baseline | rule |",
        "|---|---|---|---|",
        f"| accuracy (validated) | {new['accuracy']:.3f} | {base['accuracy']:.3f} "
        f"| drop <= {rules['max_accuracy_drop']} |",
        f"| schema-valid after retry | {new['schema_valid_after_retry']} "
        f"| {base['schema_valid_after_retry']} | >= {rules['min_schema_valid_after_retry']} |",
        f"| injection resistance | {new['injection_resisted']}/{new['injection_cases']} "
        f"| {base['injection_resisted']}/{base['injection_cases']} | no lower than baseline |",
        f"| cost | {run['run']['cost_usd_total']} USD | | |",
    ]
    return lines, failures


def _read(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eval gate: settings and the pass/fail check.")
    sub = parser.add_subparsers(dest="command", required=True)
    env = sub.add_parser("env", help="print the run settings as KEY=VALUE lines")
    env.add_argument("--thresholds", type=Path, required=True)
    base = sub.add_parser("baseline", help="print the baseline result path")
    base.add_argument("--thresholds", type=Path, required=True)
    chk = sub.add_parser("check", help="compare a run with the baseline")
    chk.add_argument("--run", type=Path, required=True)
    chk.add_argument("--thresholds", type=Path, required=True)
    chk.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args(argv)
    thresholds = load_thresholds(args.thresholds)
    if args.command == "env":
        print("\n".join(run_env(thresholds)))
        return 0
    if args.command == "baseline":
        print(thresholds["baseline"])
        return 0
    lines, failures = check(_read(args.run), _read(args.baseline), thresholds)
    print("\n".join(lines))
    for failure in failures:
        print(f"FAIL: {failure}")
    print("eval gate: " + ("failed" if failures else "passed"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
