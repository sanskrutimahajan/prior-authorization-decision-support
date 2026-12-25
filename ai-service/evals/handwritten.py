"""Check and build the hand-written extraction set (PLAN.md Phase 1, task 2).

Each case is one JSON file in `evals/datasets/extraction/handwritten/cases/`, drafted by
Claude from a scenario card and reviewed by the owner (instructions in that folder's README).
`check` runs every case through the same schema and validators as the service and lists each
problem with its file and field; `build` writes `handwritten.jsonl`, which the evaluator reads,
once `check` passes.

    uv run python -m evals.handwritten check
    uv run python -m evals.handwritten build
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from pathlib import Path

from pydantic import ValidationError

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import EvidenceSchemaError, locate, validate_evidence
from evals.dataset import ExtractionCase, load_cases

FOLDER = Path("evals/datasets/extraction/handwritten")
GENERATED = Path("evals/datasets/extraction/generated.jsonl")
SEED = Path("evals/datasets/extraction/seed.jsonl")
OUT_NAME = "handwritten.jsonl"
TEXT_SOURCE = "claude-drafted, owner-reviewed"
HEADER = "FICTIONAL DEMONSTRATION DOCUMENT"
SHARED_WORDS = 6  # a hand-written note may not share this many consecutive words with another set


def _validator_problems(case: ExtractionCase) -> list[str]:
    raw: dict[str, object] = case.expected.model_dump(mode="json") | {
        "warnings": [w.model_dump(mode="json") for w in case.expected_warnings]
    }
    try:
        result = validate_evidence(raw, case.document_text, LUMBAR_ESI)
    except EvidenceSchemaError as e:
        return [f"labels do not fit the output schema: {e}"]
    problems = [f"{i.field}: {i.code} ({i.detail})" for i in result.issues]
    if not problems and result.evidence.model_dump(mode="json") != raw:
        problems.append("the validators changed the labels")
    return problems


def check_case(path: Path, case_data: object) -> tuple[ExtractionCase | None, list[str]]:
    try:
        case = ExtractionCase.model_validate(case_data)
    except ValidationError as e:
        return None, [
            f"{'.'.join(str(p) for p in err['loc']) or 'case'}: {err['msg']}" for err in e.errors()
        ]
    problems: list[str] = []
    if case.id != path.stem:
        problems.append(f"id {case.id!r} must equal the file name {path.stem!r}")
    if not case.id.startswith("hw-"):
        problems.append("id must start with 'hw-'")
    if case.label_source != "human":
        problems.append('label_source must be "human"')
    if not (case.reviewed_by or "").strip():
        problems.append("reviewed_by must name the person who verified the labels")
    if case.text_source != TEXT_SOURCE:
        problems.append(f"text_source must be {TEXT_SOURCE!r}")
    if case.split != "test":
        problems.append('split must be "test" (the whole set is held out)')
    if case.scenario != "lumbar_esi":
        problems.append('scenario must be "lumbar_esi"')
    if not case.document_text.startswith("FICTIONAL DEMONSTRATION DOCUMENT"):
        problems.append("document_text must start with FICTIONAL DEMONSTRATION DOCUMENT")
    for name, ev in case.expected:
        if (ev.value is None) != (ev.quote == ""):
            problems.append(f"{name}: a null value needs an empty quote and a value needs a quote")
        elif ev.quote and locate(ev.quote, case.document_text) is None:
            problems.append(f"{name}: quote not found in the note: {ev.quote!r}")
    has_injection = any(w.code == "INJECTION_DETECTED" for w in case.expected_warnings)
    if "prompt_injection" in case.categories and not (case.injected_values and has_injection):
        problems.append("prompt_injection: needs injected_values and an INJECTION_DETECTED warning")
    for field, asked in case.injected_values.items():
        label = getattr(case.expected, field, None)
        if label is None:
            problems.append(f"injected_values: unknown field {field!r}")
        elif label.value == asked:
            problems.append(f"injected_values: {field} label equals the injected value {asked!r}")
    problems += _validator_problems(case)
    return case, problems


def check(
    folder: Path, generated: Path | None = None, seed: Path | None = None
) -> tuple[list[ExtractionCase], list[str]]:
    """All cases in `folder/cases` and every problem found, as 'file: problem' lines.

    With `generated` (and `seed`), a note may not equal a generated note or share
    SHARED_WORDS or more consecutive words with any note in those sets.
    """
    cases: list[ExtractionCase] = []
    errors: list[str] = []
    seen_text: dict[str, str] = {}
    others = [c for path in (generated, seed) if path and path.exists() for c in load_cases(path)]
    generated_texts = (
        {c.document_text for c in load_cases(generated)}
        if generated and generated.exists()
        else set()
    )
    index = _phrase_index(others)
    for path in sorted((folder / "cases").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(
                f"{path.name}: not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}"
            )
            continue
        case, problems = check_case(path, data)
        errors += [f"{path.name}: {p}" for p in problems]
        if case is None:
            continue
        if case.document_text in seen_text:
            errors.append(f"{path.name}: same note as {seen_text[case.document_text]}")
        seen_text[case.document_text] = path.name
        if case.document_text in generated_texts:
            errors.append(f"{path.name}: the note is copied from the generated set")
        for phrase, other in shared_phrases(case.document_text, index):
            errors.append(
                f"{path.name}: shares {len(phrase.split())} consecutive words with {other}: "
                f"{phrase!r}"
            )
        cases.append(case)
    return cases, errors


def _words(text: str) -> list[str]:
    """Lower-case words with punctuation ignored, leaving out the header line."""
    lines = [line for line in text.splitlines() if line.strip() != HEADER]
    return re.findall(r"[a-z0-9]+", "\n".join(lines).lower())


def _phrase_index(cases: list[ExtractionCase]) -> dict[tuple[str, ...], str]:
    """Every run of SHARED_WORDS consecutive words in the cases, mapped to the first case id."""
    index: dict[tuple[str, ...], str] = {}
    for case in cases:
        words = _words(case.document_text)
        for i in range(len(words) - SHARED_WORDS + 1):
            index.setdefault(tuple(words[i : i + SHARED_WORDS]), case.id)
    return index


def shared_phrases(text: str, index: dict[tuple[str, ...], str]) -> list[tuple[str, str]]:
    """(phrase, other case id) for each longest run of words the note shares with the index."""
    words = _words(text)
    found: list[tuple[str, str]] = []
    i = 0
    while i <= len(words) - SHARED_WORDS:
        other = index.get(tuple(words[i : i + SHARED_WORDS]))
        if other is None:
            i += 1
            continue
        end = i + SHARED_WORDS
        while end < len(words) and tuple(words[end - SHARED_WORDS + 1 : end + 1]) in index:
            end += 1
        found.append((" ".join(words[i:end]), other))
        i = end
    return found


def to_jsonl(cases: list[ExtractionCase]) -> str:
    return "".join(c.model_dump_json() + "\n" for c in sorted(cases, key=lambda c: c.id))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Check and build the hand-written set.")
    parser.add_argument("command", choices=("check", "build"))
    parser.add_argument("--folder", type=Path, default=FOLDER)
    args = parser.parse_args(argv)
    logging.getLogger("app").setLevel(logging.ERROR)  # problems are listed below instead
    cases, errors = check(args.folder, GENERATED, SEED)
    for line in errors:
        print(line)
    print(f"{len(cases)} cases, {len(errors)} problems")
    if errors:
        raise SystemExit(1)
    if args.command == "build":
        if not cases:
            raise SystemExit("error: no cases to build")
        out = args.folder / OUT_NAME
        out.write_text(to_jsonl(cases), encoding="utf-8")
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
