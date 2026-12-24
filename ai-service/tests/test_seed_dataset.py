"""The seed extraction dataset is consistent with its sources and with the prompt's rules."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import validate_evidence
from evals.dataset import ExtractionCase, load_cases

ROOT = Path(__file__).parents[2]
SEED = Path(__file__).parents[1] / "evals" / "datasets" / "extraction" / "seed.jsonl"
CASES = load_cases(SEED)


def test_four_seed_cases_from_ai_evaluation() -> None:
    assert [c.id for c in CASES] == [
        "seed-complete",
        "seed-conflict",
        "seed-missing-negated",
        "seed-unsupported-scope",
    ]
    assert all(c.label_source == "human" and c.reviewed_by is None for c in CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_document_text_is_the_source_file_byte_for_byte(case: ExtractionCase) -> None:
    assert case.document_text == (ROOT / case.source).read_text(encoding="utf-8")


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_expected_output_passes_the_validators_unchanged(case: ExtractionCase) -> None:
    # A label that the validators would change is wrong by the prompt's own rules.
    raw: dict[str, object] = case.expected.model_dump(mode="json") | {"warnings": []}
    result = validate_evidence(raw, case.document_text, LUMBAR_ESI)
    assert result.issues == []
    assert result.evidence.model_dump(mode="json") == raw


def _values(data: dict[str, object]) -> dict[str, object]:
    return {k: v["value"] for k, v in data.items() if isinstance(v, dict)}


def test_validated_conflict_output_matches_the_label() -> None:
    # Once the validators fix both known bugs, every value in the recorded conflict output is right.
    case = CASES[1]
    recorded = json.loads((ROOT / "ai/evaluation/conflict.actual.json").read_text("utf-8"))
    fixed = validate_evidence(recorded, case.document_text, LUMBAR_ESI).evidence
    assert _values(fixed.model_dump(mode="json")) == _values(case.expected.model_dump(mode="json"))


def test_first_missing_negated_output_differs_only_on_planned_therapy() -> None:
    # The meaning error the validators cannot catch (planned therapy reported as 6 weeks).
    case = CASES[2]
    recorded = json.loads((ROOT / "ai/evaluation/missing-negated.actual.json").read_text("utf-8"))
    fixed = validate_evidence(recorded, case.document_text, LUMBAR_ESI).evidence
    got, want = _values(fixed.model_dump(mode="json")), _values(case.expected.model_dump())
    assert {k for k in want if got[k] != want[k]} == {"physicalTherapyWeeks"}


def test_duplicate_ids_are_rejected(tmp_path: Path) -> None:
    line = SEED.read_text(encoding="utf-8").splitlines()[0]
    dup = tmp_path / "dup.jsonl"
    dup.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_cases(dup)
