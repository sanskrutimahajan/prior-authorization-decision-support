"""Label balance and the "always answer the majority" baseline for an extraction dataset.

For each field, the majority answer is the most common expected value in the dev split (text
compared after `normalize_name`, so "LESI" and "lesi" are one answer). Its accuracy on dev and on
test shows how much of a model's accuracy a constant answer would already get. No model is called.

    uv run python -m evals.baselines --data evals/datasets/extraction/generated.jsonl \
        --out evals/results/baseline_majority.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from app.extraction.scope import normalize_name
from evals.dataset import ExpectedEvidence, ExtractionCase, load_cases

FIELDS = tuple(ExpectedEvidence.model_fields)
SPLITS = ("dev", "test")
Answer = bool | float | str | None


def _answer(value: Any) -> Answer:
    if isinstance(value, str):
        return normalize_name(value)
    if isinstance(value, bool) or value is None:
        return value
    return float(value)


def _kind(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    return "value"


def compute(cases: list[ExtractionCase], data_path: str) -> dict[str, Any]:
    by_split = {s: [c for c in cases if c.split == s] for s in SPLITS}
    fields: dict[str, Any] = {}
    for name in FIELDS:
        dev_answers = Counter(_answer(getattr(c.expected, name).value) for c in by_split["dev"])
        majority = dev_answers.most_common(1)[0][0]
        accuracy = {
            s: round(
                sum(_answer(getattr(c.expected, name).value) == majority for c in group)
                / len(group),
                3,
            )
            for s, group in by_split.items()
        }
        balance = {
            s: dict(sorted(Counter(_kind(getattr(c.expected, name).value) for c in group).items()))
            for s, group in by_split.items()
        }
        fields[name] = {"majority": majority, "accuracy": accuracy, "balance": balance}
    return {
        "dataset": data_path,
        "cases": {s: len(g) for s, g in by_split.items()},
        "majority_from": "dev",
        "fields": fields,
    }


def render_markdown(result: dict[str, Any]) -> str:
    """The README tables, rendered from the committed JSON."""
    head = (
        "| field | dev true | dev false | dev value | dev null "
        "| test true | test false | test value | test null |\n"
        "|---|---|---|---|---|---|---|---|---|\n"
    )
    rows = []
    for name, f in result["fields"].items():
        cells = [
            str(f["balance"][s].get(k, 0))
            for s in SPLITS
            for k in ("true", "false", "value", "null")
        ]
        rows.append(f"| {name} | " + " | ".join(cells) + " |")
    balance = head + "\n".join(rows) + "\n"
    head2 = "| field | majority answer (from dev) | accuracy on dev | accuracy on test |\n"
    head2 += "|---|---|---|---|\n"
    rows2 = [
        f"| {name} | {json.dumps(f['majority'])} | {f['accuracy']['dev']:.3f} "
        f"| {f['accuracy']['test']:.3f} |"
        for name, f in result["fields"].items()
    ]
    return balance + "\n" + head2 + "\n".join(rows2) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Label balance and majority-answer baseline.")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    result = compute(load_cases(args.data), args.data.as_posix())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(render_markdown(result))


if __name__ == "__main__":
    main()
