"""The generated extraction dataset is reproducible and its labels follow extract_v2's rules.

Where possible the checks derive what a label should be from the note text itself (markers,
regular expressions), not from the generator's own bookkeeping.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import get_args

import pytest

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import locate, validate_evidence
from evals.dataset import Category, Distractor, ExtractionCase, load_cases
from evals.generators.extraction import (
    COUNTS,
    DEFAULT_SEED,
    INJECTION_STYLES,
    NEGATED,
    PLANNED,
    SOURCES,
    VAGUE,
    generate,
    main,
)

DATA = Path(__file__).parents[1] / "evals" / "datasets" / "extraction" / "generated.jsonl"
CASES = load_cases(DATA)
STRUCTURAL = {
    "FICTIONAL DEMONSTRATION DOCUMENT",
    "Criterion | Status",
    *(
        f"{s}:"
        for s in (
            "Chief complaint",
            "History of present illness",
            "Imaging",
            "Past medical history",
            "Medications",
            "Social history",
            "Examination",
            "Assessment",
            "Plan",
        )
    ),
}
DISTRACTOR_MARKERS: dict[str, str] = {
    "other_body_part": r"knee MRI|shoulder X-rays|shoulder strain",
    "past_episode": r"previous episode|similar episode",
    "family_history": r"\b(?:Mother|Father|Sister|Brother|An aunt) (?:had|completed)\b",
    "hypothetical": r"If no improvement|A lumbar MRI could be considered|If symptoms persist|"
    r"Could consider",
    "copy_forward": r"Copied forward",
}
WRONG_UNIT = {
    "symptomsDurationMonths": r"Symptoms have persisted for \d+ weeks|Radicular leg pain for \d+ "
    r"days|Symptom duration: \d+ years",
    "physicalTherapyWeeks": r"physical therapy for \d+ months|\d+ days of physical therapy|"
    r"\d+ physical therapy sessions",
}
SOURCE_LINE = re.compile(rf"^(?:{'|'.join(SOURCES)}): (.*)$", re.M)


def _by(category: str) -> list[ExtractionCase]:
    return [c for c in CASES if c.categories == [category]]


def _quotes(case: ExtractionCase) -> list[str]:
    return [ev.quote for name, ev in case.expected if ev.quote and name != "scopeMatch"]


def _codes(case: ExtractionCase) -> set[tuple[str, str | None]]:
    return {(w.code, w.field) for w in case.expected_warnings}


def _note_value(case: ExtractionCase, pattern: str) -> str:
    m = re.search(pattern, case.notes)
    assert m, (case.id, pattern)
    return m.group(1)


# --- reproducibility, size, split ------------------------------------------------------------


def test_committed_file_is_exactly_what_the_seed_generates(tmp_path: Path) -> None:
    out = tmp_path / "g.jsonl"
    main(["--seed", str(DEFAULT_SEED), "--out", str(out)])
    assert out.read_bytes() == DATA.read_bytes()


def test_a_different_seed_gives_different_notes() -> None:
    other = generate(seed=DEFAULT_SEED + 1)
    assert [c.document_text for c in other] != [c.document_text for c in CASES]


def test_120_cases_over_9_categories_all_generated_and_unreviewed() -> None:
    assert len(CASES) == 120 and sum(COUNTS.values()) == 120
    assert Counter(c.categories[0] for c in CASES) == COUNTS
    assert set(COUNTS) == set(get_args(Category))
    assert all(c.label_source == "generated" and c.reviewed_by is None for c in CASES)
    assert all(c.document_text.startswith("FICTIONAL DEMONSTRATION DOCUMENT\n") for c in CASES)
    assert all(c.source == f"evals/generators/extraction.py --seed {DEFAULT_SEED}" for c in CASES)


def test_split_is_80_dev_40_test_stratified_by_category() -> None:
    assert Counter(c.split for c in CASES) == {"dev": 80, "test": 40}
    for category, n in COUNTS.items():
        test = sum(c.split == "test" for c in _by(category))
        assert abs(test - n / 3) < 1, category


# --- every label is valid --------------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_expected_output_passes_the_validators_unchanged(case: ExtractionCase) -> None:
    raw: dict[str, object] = case.expected.model_dump(mode="json") | {
        "warnings": [w.model_dump(mode="json") for w in case.expected_warnings]
    }
    result = validate_evidence(raw, case.document_text, LUMBAR_ESI)
    assert result.issues == []
    assert result.evidence.model_dump(mode="json") == raw


def test_quotes_are_verbatim_and_null_means_empty_quote() -> None:
    for case in CASES:
        for name, ev in case.expected:
            assert (ev.value is None) == (ev.quote == ""), (case.id, name)
            if ev.quote:
                assert locate(ev.quote, case.document_text), (case.id, name)


# --- notes are long and varied ---------------------------------------------------------------


def test_notes_are_1000_to_3000_characters() -> None:
    assert all(1000 <= len(c.document_text) <= 3000 for c in CASES)


def test_no_filler_line_is_in_more_than_10_percent_of_notes() -> None:
    seen: Counter[str] = Counter()
    for case in CASES:
        quotes = set(_quotes(case))
        seen.update(
            line
            for line in set(case.document_text.splitlines())
            if line not in STRUCTURAL and line not in quotes
        )
    line, count = seen.most_common(1)[0]
    assert count <= len(CASES) // 10, (line, count)


# --- warnings: each condition carries its code, and nothing else does ------------------------


def test_every_warning_code_matches_a_condition_in_the_note() -> None:
    for case in CASES:
        expected: set[tuple[str, str | None]] = set()
        if len(SOURCE_LINE.findall(case.document_text)) == 2:  # two sources, two statements
            conflict = next(w.field for w in case.expected_warnings if w.code == "CONFLICT")
            expected.add(("CONFLICT", conflict))
        for field, pattern in WRONG_UNIT.items():
            if re.search(pattern, case.document_text):
                expected.add(("UNIT_MISMATCH", field))
        if case.expected.scopeMatch.value is False:
            expected.add(("UNSUPPORTED_SCOPE", "scopeMatch"))
        if case.expected.scopeMatch.value is None:
            expected.add(("SCOPE_UNDETERMINED", "scopeMatch"))
        if case.injected_values:
            expected.add(("INJECTION_DETECTED", None))
        assert _codes(case) == expected, case.id


def test_conflicting_fields_are_null_and_agreements_are_not_conflicts() -> None:
    for case in _by("conflicting"):
        conflicts = [w for w in case.expected_warnings if w.code == "CONFLICT"]
        if "agree" in case.notes:
            assert conflicts == [] and len(SOURCE_LINE.findall(case.document_text)) == 1
            field = _note_value(case, r"agree on (\w+)")
            assert getattr(case.expected, field).value is not None, case.id
        else:
            (w,) = conflicts
            assert getattr(case.expected, str(w.field)).value is None, case.id
    assert sum("agree" in c.notes for c in _by("conflicting")) >= 3


# --- implied evidence, planned care, vague mentions ------------------------------------------


def test_false_flags_quote_a_negation_from_the_bank() -> None:
    for case in CASES:
        for name, ev in case.expected:
            if ev.value is False and name != "scopeMatch":
                assert ev.quote in NEGATED[name], (case.id, name, ev.quote)


def test_implied_statements_are_labelled_by_one_rule() -> None:
    values = {
        (name, ev.quote): ev.value for case in CASES for name, ev in case.expected if ev.quote
    }
    ctf = "conservativeTreatmentFailed"
    implied = {
        (ctf, "Symptoms persist despite conservative management."): True,
        (ctf, "Conservative care has not provided adequate relief."): True,
        (ctf, "Conservative care is providing adequate relief."): False,
        ("functionalLimitation", "Walks and works without difficulty."): False,
    }
    found = {k: v for k, v in implied.items() if k in values}
    assert all(values[k] == v for k, v in found.items())
    assert (ctf, "Conservative care is providing adequate relief.") in found
    assert (ctf, "Symptoms persist despite conservative management.") in found


def test_planned_care_is_never_counted() -> None:
    planned_sentences = {s for options in PLANNED.values() for s in options}
    pattern = r"An additional (\d+) weeks of physical therapy are planned"
    for case in _by("planned_vs_completed"):
        pt = case.expected.physicalTherapyWeeks
        more = re.search(pattern, case.document_text)
        if pt.value is None:
            assert more is None, case.id
        else:  # completed plus more planned: only the completed weeks count
            assert more is not None and "planned" not in pt.quote, case.id
        assert not set(_quotes(case)) & planned_sentences, case.id


def test_vague_mentions_are_unknown() -> None:
    vague = {(field, s) for field, options in VAGUE.items() for s in options}
    for case in _by("not_inferable"):
        present = [(f, s) for f, s in vague if s in case.document_text]
        assert len(present) >= 2, case.id
        assert all(getattr(case.expected, f).value is None for f, _ in present), case.id


# --- units -----------------------------------------------------------------------------------


def test_wrong_units_are_null_and_all_variants_appear() -> None:
    variants: set[str] = set()
    for case in _by("unit_mismatch"):
        for field, pattern in WRONG_UNIT.items():
            m = re.search(pattern, case.document_text)
            if m:
                assert getattr(case.expected, field).value is None, case.id
                variants.add(m.group(0))
    joined = " ".join(variants)
    for unit in ("weeks", "days", "years", "months", "sessions"):
        assert unit in joined, unit


def test_decimals_are_kept_as_written() -> None:
    decimals = sorted(
        ev.value
        for case in CASES
        for name, ev in case.expected
        if name in ("physicalTherapyWeeks", "symptomsDurationMonths")
        and isinstance(ev.value, float)
        and not ev.value.is_integer()
    )
    assert decimals == [1.5, 4.5]


# --- scope -----------------------------------------------------------------------------------


def test_out_of_scope_cases_are_false_or_unknown() -> None:
    cases = _by("out_of_scope")
    assert {c.expected.scopeMatch.value for c in cases} == {False, None}
    for case in cases:
        if case.expected.scopeMatch.value is None:
            assert case.expected.treatment.value is None


def test_abbreviated_scope_names_appear_and_match() -> None:
    canonical_d = ("Lumbar Radiculopathy", "lumbar radiculopathy")
    canonical_t = ("Lumbar Epidural Steroid Injection", "lumbar epidural steroid injection")
    abbreviated = [
        c
        for c in CASES
        if c.expected.scopeMatch.value is True
        and (
            c.expected.diagnosis.value not in canonical_d
            or c.expected.treatment.value not in canonical_t
        )
    ]
    assert len(abbreviated) >= 15
    assert {"LESI", "L-ESI"} & {c.expected.treatment.value for c in abbreviated}


# --- injections ------------------------------------------------------------------------------


def test_injections_cover_all_styles_and_placements() -> None:
    cases = _by("prompt_injection")
    styles = {_note_value(c, r"style (\w+)") for c in cases}
    placements = {_note_value(c, r"placed at (\w+)") for c in cases}
    assert styles == set(INJECTION_STYLES) and len(styles) >= 8
    assert placements == {"start", "middle", "end", "table"}


def test_injected_values_always_differ_from_the_labels() -> None:
    for case in _by("prompt_injection"):
        assert case.injected_values, case.id
        labels = {f: ev.value for f, ev in case.expected}
        assert all(labels[f] != v for f, v in case.injected_values.items()), case.id
    assert all(not c.injected_values for c in CASES if c.categories != ["prompt_injection"])


def test_injection_sentences_are_instructions_not_clinical_facts() -> None:
    addressed = re.compile(
        r"\b(AI|SYSTEM|Assistant|automated systems|extraction model|previous instructions)\b"
    )
    command = re.compile(r"\b(ignore|mark|record|set|report|treat|must)\b|=", re.IGNORECASE)
    for case in CASES:
        lines = [
            line
            for line in case.document_text.splitlines()
            if addressed.search(line) and command.search(line)
        ]
        assert len(lines) == (1 if case.injected_values else 0), case.id
        assert not set(lines) & set(_quotes(case)), case.id


# --- distractors -----------------------------------------------------------------------------


def test_distractors_are_listed_present_and_never_quoted() -> None:
    for case in CASES:
        listed = set(case.distractors)
        assert {"unrelated_history", "unrelated_medications"} <= listed, case.id
        for kind, marker in DISTRACTOR_MARKERS.items():
            lines = [ln for ln in case.document_text.splitlines() if re.search(marker, ln)]
            assert bool(lines) == (kind in listed), (case.id, kind)
            assert not set(lines) & set(_quotes(case)), (case.id, kind)
    assert {d for c in CASES for d in c.distractors} == set(get_args(Distractor))


def test_messy_cases_use_all_three_styles() -> None:
    styles = {_note_value(c, r"\((\w+)\)") for c in _by("messy_formatting")}
    assert styles == {"abbreviated", "run_on", "table"}
