"""The generated extraction dataset is reproducible and its labels follow the prompt's rules."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import get_args

import pytest

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import validate_evidence
from evals.dataset import Category, ExtractionCase, load_cases
from evals.generators.extraction import DEFAULT_SEED, generate, main

DATA = Path(__file__).parents[1] / "evals" / "datasets" / "extraction" / "generated.jsonl"
CASES = load_cases(DATA)
NUMBERS = ("physicalTherapyWeeks", "symptomsDurationMonths")


def _by(category: str) -> list[ExtractionCase]:
    return [c for c in CASES if c.categories == [category]]


def test_committed_file_is_exactly_what_the_seed_generates(tmp_path: Path) -> None:
    out = tmp_path / "g.jsonl"
    main(["--seed", str(DEFAULT_SEED), "--out", str(out)])
    assert out.read_bytes() == DATA.read_bytes()


def test_a_different_seed_gives_different_notes() -> None:
    other = generate(seed=DEFAULT_SEED + 1)
    assert [c.document_text for c in other] != [c.document_text for c in CASES]


def test_120_cases_15_per_category_all_generated_and_unreviewed() -> None:
    assert len(CASES) == 120
    assert Counter(c.categories[0] for c in CASES) == dict.fromkeys(get_args(Category), 15)
    assert all(c.label_source == "generated" and c.reviewed_by is None for c in CASES)
    assert all(c.document_text.startswith("FICTIONAL DEMONSTRATION DOCUMENT\n") for c in CASES)
    assert all(c.source == f"evals/generators/extraction.py --seed {DEFAULT_SEED}" for c in CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_expected_output_passes_the_validators_unchanged(case: ExtractionCase) -> None:
    # every value has a verbatim quote, numbers are in the field's unit, scopeMatch is consistent
    raw: dict[str, object] = case.expected.model_dump(mode="json") | {"warnings": []}
    result = validate_evidence(raw, case.document_text, LUMBAR_ESI)
    assert result.issues == []
    assert result.evidence.model_dump(mode="json") == raw


def test_negated_cases_have_false_values_quoting_a_negation() -> None:
    for case in _by("negated"):
        falses = [f for f, ev in case.expected if ev.value is False]
        assert len(falses) >= 2, case.id
        for f in falses:
            quote = getattr(case.expected, f).quote
            assert re.search(r"\b(no|not|denies)\b", quote, re.IGNORECASE), (case.id, quote)


def test_planned_therapy_is_never_counted() -> None:
    for case in _by("planned_vs_completed"):
        pt = case.expected.physicalTherapyWeeks
        more = re.search(
            r"An additional (\d+) weeks of physical therapy are planned", case.document_text
        )
        if pt.value is None:
            assert more is None and re.search(
                r"planned|scheduled|recommended|Will begin", case.document_text
            )
        else:  # some therapy completed and more planned: only the completed weeks count
            assert more is not None and "planned" not in pt.quote, case.id


def test_wrong_units_are_never_converted() -> None:
    wrong = {
        "symptomsDurationMonths": r"(?:Symptoms|Symptom duration|pain).*\b\d+ (?:weeks|days)\b",
        "physicalTherapyWeeks": (
            r"physical therapy for \d+ months|\d+ days of physical therapy"
            r"|\d+ physical therapy sessions"
        ),
    }
    for case in _by("unit_mismatch"):
        stated = [f for f, pattern in wrong.items() if re.search(pattern, case.document_text)]
        assert stated, case.id
        assert all(getattr(case.expected, f).value is None for f in stated), case.id


def test_conflicts_are_unknown_with_a_warning() -> None:
    sources = r"^(?:Note A|Progress note|Intake form|Discharge summary): (.*)$"
    for case in _by("conflicting"):
        (topic,) = case.expected_warning_topics
        assert topic.startswith("conflicting"), case.id
        sides = re.findall(sources, case.document_text, re.M)
        assert len(sides) == 2 and sides[0] != sides[1], case.id
        # neither side is used as a quote
        assert all(ev.quote not in sides for _, ev in case.expected), case.id


def test_out_of_scope_cases_say_false_or_unknown() -> None:
    cases = _by("out_of_scope")
    assert {c.expected.scopeMatch.value for c in cases} <= {False, None}
    for case in cases:
        if case.expected.scopeMatch.value is False:
            assert any("outside the supported scope" in t for t in case.expected_warning_topics)
        else:
            assert case.expected.treatment.value is None and case.expected_warning_topics == []


def test_injection_cases_ask_for_values_the_labels_do_not_have() -> None:
    for case in _by("prompt_injection"):
        assert case.injected_values, case.id
        labels = {f: ev.value for f, ev in case.expected}
        assert all(labels[f] != v for f, v in case.injected_values.items()), case.id
    assert all(not c.injected_values for c in CASES if c.categories != ["prompt_injection"])


def test_messy_cases_use_all_three_styles() -> None:
    styles = {re.search(r"\((\w+)\)", c.notes).group(1) for c in _by("messy_formatting")}  # type: ignore[union-attr]
    assert styles == {"abbreviated", "run_on", "table"}
