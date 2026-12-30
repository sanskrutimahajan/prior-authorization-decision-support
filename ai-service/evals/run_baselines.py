"""Score the two baselines with the field-level evaluator (`evals/metrics.py`), on dev only.

- majority-v1: every case gets each field's most common dev label, with no quote. Its raw stage
  shows what a constant answer scores; its validated stage shows the validators removing every
  value that has no quote.
- regex-esi-v1: the rules-and-regex extractor in `evals/baselines_regex.py`.

The split gate (`evals.splits.open_test_run`) runs first, so the dataset must match its frozen
manifest. Results are deterministic (seeded bootstrap), and a test regenerates them and compares.

    uv run python -m evals.run_baselines --data evals/datasets/extraction/generated.jsonl
"""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from app.extraction.profiles import PROFILES
from app.extraction.scope import normalize_name
from app.extraction.validators import validate_evidence
from evals.baselines_regex import SYSTEM as REGEX_SYSTEM
from evals.baselines_regex import predict as regex_predict
from evals.dataset import ExtractionCase, load_cases
from evals.metrics import CasePrediction, evaluate, render_markdown, write_report
from evals.splits import open_test_run, verify

MAJORITY_SYSTEM = "majority-v1"
RESULTS = Path("evals/results")


def _key(value: Any) -> Any:
    return normalize_name(value) if isinstance(value, str) else value


def majority_answer(dev: list[ExtractionCase]) -> dict[str, Any]:
    """Each field's most common dev label (text grouped after normalize_name), with no quote."""
    out: dict[str, Any] = {}
    for name in type(dev[0].expected).model_fields:
        values = [getattr(c.expected, name).value for c in dev]
        top = Counter(_key(v) for v in values).most_common(1)[0][0]
        written = Counter(v for v in values if _key(v) == top).most_common(1)[0][0]
        out[name] = {"value": written, "quote": ""}
    out["warnings"] = []
    return out


def majority_predictions(
    cases: list[ExtractionCase], answer: dict[str, Any]
) -> list[CasePrediction]:
    preds = []
    for case in cases:
        profile = PROFILES[case.scenario]
        validated = validate_evidence(
            answer, case.document_text, profile.scope, profile.schema
        ).evidence
        preds.append(
            CasePrediction(
                case_id=case.id,
                status="ok",
                raw=answer,
                validated=validated,
                model_call=False,
                attempts=0,
            )
        )
    return preds


def score(data: Path) -> dict[str, dict[str, Any]]:
    open_test_run(data, "dev", None)
    manifest = verify(data)
    dev = [c for c in load_cases(data) if c.split == "dev"]
    reports = {
        MAJORITY_SYSTEM: evaluate(
            dev, majority_predictions(dev, majority_answer(dev)), MAJORITY_SYSTEM
        ),
        REGEX_SYSTEM: evaluate(dev, [regex_predict(c) for c in dev], REGEX_SYSTEM),
    }
    for report in reports.values():
        report["dataset"] = {
            "file": data.name,
            "sha256": manifest["dataset_sha256"],
            "dev_labels_sha256": manifest["splits"]["dev"]["labels_sha256"],
        }
    return reports


def result_path(system: str) -> Path:
    return RESULTS / f"baseline_{system}.dev.json"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Score the baselines on dev.")
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args(argv)
    logging.getLogger("app").setLevel(logging.ERROR)  # one log line per validator fix otherwise
    for system, report in score(args.data).items():
        write_report(report, result_path(system))
        print(render_markdown(report))


if __name__ == "__main__":
    main()
