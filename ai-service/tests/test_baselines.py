"""The committed baseline file and the README tables come from the dataset as it is."""

from __future__ import annotations

import json
from pathlib import Path

from evals.baselines import compute, render_markdown
from evals.dataset import load_cases

ROOT = Path(__file__).parents[1]
DATA = "evals/datasets/extraction/generated.jsonl"
RESULT = ROOT / "evals" / "results" / "baseline_majority.json"
README = ROOT / "evals" / "datasets" / "extraction" / "README.md"


def test_committed_baseline_matches_the_dataset() -> None:
    fresh = compute(load_cases(ROOT / DATA), DATA)
    assert json.loads(RESULT.read_text(encoding="utf-8")) == json.loads(json.dumps(fresh))


def test_readme_tables_are_rendered_from_the_committed_file() -> None:
    tables = render_markdown(json.loads(RESULT.read_text(encoding="utf-8")))
    assert tables in README.read_text(encoding="utf-8")


def test_majority_answer_and_accuracy_are_computed_from_dev() -> None:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert result["cases"] == {"dev": 100, "test": 50} and result["majority_from"] == "dev"
    scope = result["fields"]["scopeMatch"]
    assert scope["majority"] is True
    dev = scope["balance"]["dev"]
    assert scope["accuracy"]["dev"] == round(dev["true"] / sum(dev.values()), 3)
