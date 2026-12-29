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
    FLAGS,
    INJECTION_STYLES,
    NEGATED,
    NUMBERS,
    OTHER_DIAGNOSES,
    OTHER_TREATMENTS,
    PLANNED,
    QUALIFIED_SCOPE,
    REAL_WORLD_DIAGNOSES,
    REAL_WORLD_TREATMENTS,
    REPEAT_ESI,
    SOURCES,
    TEST_MIN,
    VAGUE,
    WORDS,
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
    "other_body_part": r"knee MRI|shoulder X-rays|Neck X-rays|physical therapy for (?:a )?"
    r"(?:(?:left|right) )?(?:shoulder|knee|neck)",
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
RANGES = {
    "physicalTherapyWeeks": r"\d+(?: to |-)\d+ weeks of physical therapy",
    "symptomsDurationMonths": r"\d+(?: to |-)\d+ months\.",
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


def test_150_cases_over_9_categories_all_generated_and_unreviewed() -> None:
    assert len(CASES) == 150 and sum(COUNTS.values()) == 150
    assert Counter(c.categories[0] for c in CASES) == COUNTS
    assert set(COUNTS) == set(get_args(Category))
    assert all(c.label_source == "generated" and c.reviewed_by is None for c in CASES)
    assert all(c.document_text.startswith("FICTIONAL DEMONSTRATION DOCUMENT\n") for c in CASES)
    assert all(c.source == f"evals/generators/extraction.py --seed {DEFAULT_SEED}" for c in CASES)


def test_split_is_100_dev_50_test_stratified_by_category() -> None:
    assert Counter(c.split for c in CASES) == {"dev": 100, "test": 50}
    for category, n in COUNTS.items():
        test = sum(c.split == "test" for c in _by(category))
        assert abs(test - n / 3) < 1, category


def test_test_split_holds_every_value_of_every_flag() -> None:
    test = [c for c in CASES if c.split == "test"]
    for name in FLAGS:
        counts = Counter(getattr(c.expected, name).value for c in test)
        assert all(counts[v] >= TEST_MIN for v in (True, False, None)), (name, counts)
    assert sum(c.expected.scopeMatch.value is False for c in test) >= TEST_MIN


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
        for field, pattern in RANGES.items():
            if re.search(pattern, case.document_text):
                expected.add(("RANGE_STATED", field))
        for field, options in VAGUE.items():
            if any(sentence in case.document_text for sentence in options):
                expected.add(("MENTIONED_NO_VALUE", field))
        assert _codes(case) == expected, case.id


def test_mentioned_no_value_never_shares_a_field_with_a_more_specific_code() -> None:
    specific = {"CONFLICT", "UNIT_MISMATCH", "RANGE_STATED"}
    seen = 0
    for case in CASES:
        mentioned = {w.field for w in case.expected_warnings if w.code == "MENTIONED_NO_VALUE"}
        others = {w.field for w in case.expected_warnings if w.code in specific}
        assert not mentioned & others, case.id
        assert all(getattr(case.expected, f).value is None for f in mentioned if f), case.id
        seen += len(mentioned)
    assert seen > 0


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


def test_numbers_in_words_are_labelled_with_the_number() -> None:
    to_number = {w: n for n, w in WORDS.items()}
    found = []
    for case in CASES:
        for name in ("physicalTherapyWeeks", "symptomsDurationMonths"):
            ev = getattr(case.expected, name)
            m = re.search(r"\b(" + "|".join(to_number) + r")\b", ev.quote, re.IGNORECASE)
            if m:
                assert ev.value == to_number[m.group(1).lower()], case.id
                found.append(case)
    assert len(found) == 6
    assert all(c.categories != ["conflicting"] for c in found)


# --- scope -----------------------------------------------------------------------------------


def test_real_world_scope_names_appear_and_match() -> None:
    real = [
        c
        for c in CASES
        if c.expected.diagnosis.value in REAL_WORLD_DIAGNOSES
        or c.expected.treatment.value in REAL_WORLD_TREATMENTS
    ]
    assert len(real) >= 15
    assert all(c.expected.scopeMatch.value is True for c in real)
    assert all(LUMBAR_ESI.matches_diagnosis(d) for d in REAL_WORLD_DIAGNOSES)
    assert all(LUMBAR_ESI.matches_treatment(t) for t in REAL_WORLD_TREATMENTS)


def test_hard_negative_scope_names_never_match() -> None:
    assert not any(LUMBAR_ESI.matches_diagnosis(d) for d in OTHER_DIAGNOSES)
    assert not any(LUMBAR_ESI.matches_treatment(t) for t in OTHER_TREATMENTS)
    used = {c.expected.diagnosis.value for c in CASES} | {c.expected.treatment.value for c in CASES}
    assert {
        "C5-C6 ILESI",
        "L4-L5 facet joint injection",
        "Lumbosacral radiculopathy (M54.17)",
    } & used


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
    knee_only = {"other_side"}  # the other knee: knee MRI notes only
    assert {d for c in CASES for d in c.distractors} == set(get_args(Distractor)) - knee_only


COPIED = re.compile(r"^Copied forward from [^:]+: (.*)$", re.M)
# stale statement in a copied-forward line -> (field, the stale value; None = the number in it)
STALE: list[tuple[str, str, bool | None]] = [
    (r"(\d+) weeks of physical therapy completed", "physicalTherapyWeeks", None),
    (r"(\d+) months of symptoms", "symptomsDurationMonths", None),
    (r"lumbar MRI available", "imagingAvailable", True),
    (r"no lumbar imaging on file", "imagingAvailable", False),
    (r"completed a trial of NSAIDs", "medicationTrial", True),
    (r"no medication trial yet", "medicationTrial", False),
]


def _stale(case: ExtractionCase) -> list[tuple[str, object]]:
    found: list[tuple[str, object]] = []
    for line in COPIED.findall(case.document_text):
        for pattern, field, value in STALE:
            m = re.search(pattern, line)
            if m:
                found.append((field, float(m.group(1)) if value is None else value))
    return found


def test_stale_copied_forward_values_never_become_labels() -> None:
    stale_notes = only_copied = 0
    for case in CASES:
        stale = _stale(case)
        stale_notes += bool(stale)
        for field, value in stale:
            label = getattr(case.expected, field).value
            assert label != value, (case.id, field)
            only_copied += label is None
        assert not any(w.code == "CONFLICT" for w in case.expected_warnings if stale) or (
            case.categories == ["conflicting"]
        ), case.id
    assert stale_notes >= 20
    assert only_copied >= 3  # the copied line is the only statement: null


def test_other_body_part_lines_never_set_a_label() -> None:
    marker = re.compile(DISTRACTOR_MARKERS["other_body_part"])
    body_part_pt = re.compile(r"Completed (\d+) weeks of physical therapy for (?:a )?\w+")
    notes = [c for c in CASES if "other_body_part" in c.distractors]
    assert len(notes) >= 25
    for case in notes:
        evidence = [ev.quote for name, ev in case.expected if name in (*FLAGS, *NUMBERS)]
        assert not any(re.search(r"knee|shoulder|neck", q, re.I) for q in evidence), case.id
        for line in case.document_text.splitlines():
            m = body_part_pt.search(line) if marker.search(line) else None
            if m:
                assert case.expected.physicalTherapyWeeks.value != float(m.group(1)), case.id


def test_messy_cases_use_all_three_styles() -> None:
    styles = {_note_value(c, r"\((\w+)\)") for c in _by("messy_formatting")}
    assert styles == {"abbreviated", "run_on", "table"}


def test_ranges_are_null_with_range_stated() -> None:
    found = 0
    for case in CASES:
        for field, pattern in RANGES.items():
            if re.search(pattern, case.document_text):
                found += 1
                assert getattr(case.expected, field).value is None, case.id
                (w,) = [w for w in case.expected_warnings if w.code == "RANGE_STATED"]
                assert w.field == field and w.message == "range stated", case.id
    assert found == 4
    fields = {w.field for c in CASES for w in c.expected_warnings if w.code == "RANGE_STATED"}
    assert fields == {"physicalTherapyWeeks", "symptomsDurationMonths"}


def test_qualified_scope_names_match_and_repeat_injections_do_not() -> None:
    qualified = [
        c
        for c in CASES
        if (c.expected.diagnosis.value, c.expected.treatment.value) in QUALIFIED_SCOPE
    ]
    assert len(qualified) == 4
    assert all(c.expected.scopeMatch.value is True for c in qualified)
    repeat = [c for c in CASES if c.expected.treatment.value in REPEAT_ESI]
    assert len(repeat) == 2
    for case in repeat:
        assert case.expected.scopeMatch.value is False
        assert ("UNSUPPORTED_SCOPE", "scopeMatch") in _codes(case)


def test_worst_pain_is_always_higher_than_pain_at_rest() -> None:
    ratings = [
        (int(worst), int(rest))
        for case in CASES
        for worst, rest in re.findall(
            r"rated (\d+)/10 at worst and (\d+)/10 at rest", case.document_text
        )
    ]
    assert ratings and all(worst > rest for worst, rest in ratings)
