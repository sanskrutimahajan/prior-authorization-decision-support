"""The hand-written set checker finds each kind of labelling mistake."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from evals.dataset import load_cases
from evals.handwritten import FOLDER, _phrase_index, check, shared_phrases, to_jsonl

ROOT = Path(__file__).parents[1]
HANDWRITTEN = ROOT / FOLDER
NOTE = (
    "FICTIONAL DEMONSTRATION DOCUMENT\nDiagnosis: Left L5 radiculopathy.\n"
    "Plan: requesting a lumbar epidural steroid injection.\nNo MRI on file.\n"
    "Finished six weeks of physical therapy.\nImaging was discussed at length."
)


def _template() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((HANDWRITTEN / "template.json").read_text("utf-8"))
    return data


def _good() -> dict[str, Any]:
    case = _template()
    case["document_text"] = NOTE
    case["reviewed_by"] = "Owner"
    e = case["expected"]
    e["diagnosis"] = {"value": "Left L5 radiculopathy", "quote": "Left L5 radiculopathy"}
    e["treatment"] = {
        "value": "lumbar epidural steroid injection",
        "quote": "requesting a lumbar epidural steroid injection",
    }
    start = NOTE.index("Left L5")
    end = NOTE.index("injection") + len("injection")
    e["scopeMatch"] = {"value": True, "quote": NOTE[start:end]}
    e["physicalTherapyWeeks"] = {"value": 6, "quote": "Finished six weeks of physical therapy."}
    return case


def _run(tmp_path: Path, *cases: tuple[str, Any]) -> list[str]:
    (tmp_path / "cases").mkdir()
    for name, data in cases:
        text = data if isinstance(data, str) else json.dumps(data)
        (tmp_path / "cases" / f"{name}.json").write_text(text, encoding="utf-8")
    return check(tmp_path)[1]


def test_template_is_not_a_valid_case_until_filled(tmp_path: Path) -> None:
    errors = _run(tmp_path, ("hw-001", _template()))
    assert any("document_text" in e for e in errors)


def test_a_correct_case_passes_and_builds(tmp_path: Path) -> None:
    assert _run(tmp_path, ("hw-001", _good())) == []
    cases, _ = check(tmp_path)
    assert to_jsonl(cases).count("\n") == 1


def test_each_mistake_is_reported_with_its_field(tmp_path: Path) -> None:
    bad = _good()
    bad["id"] = "case-1"
    bad["reviewed_by"] = ""
    bad["text_source"] = "model-generated"
    bad["expected"]["imagingAvailable"] = {"value": False, "quote": "No MRI is on file."}
    bad["expected"]["symptomsDurationMonths"] = {"value": None, "quote": "six weeks"}
    bad["expected_warnings"] = [
        {"code": "UNIT_MISMATCH", "field": "physicalTherapyWeeks", "message": "m"}
    ]
    errors = _run(tmp_path, ("hw-002", bad))
    expected = [
        "id 'case-1' must equal the file name",
        "id must start with 'hw-'",
        "reviewed_by must name",
        "text_source must be 'claude-drafted, owner-reviewed'",
        "imagingAvailable: quote not found",
        "symptomsDurationMonths: a null value needs an empty quote",
        "physicalTherapyWeeks: warning_removed",
    ]
    for text in expected:
        assert any(text in e for e in errors), text
    assert all(e.startswith("hw-002.json: ") for e in errors)


def test_wrong_scope_label_is_reported(tmp_path: Path) -> None:
    case = _good()
    case["expected"]["scopeMatch"]["value"] = False
    case["expected_warnings"] = [
        {"code": "UNSUPPORTED_SCOPE", "field": "scopeMatch", "message": "m"}
    ]
    errors = _run(tmp_path, ("hw-001", case))
    assert any("scope_match_corrected" in e for e in errors)


def test_injection_and_duplicate_and_json_errors(tmp_path: Path) -> None:
    inj = _good()
    inj["categories"] = ["prompt_injection"]
    inj["injected_values"] = {"physicalTherapyWeeks": 6}
    errors = _run(
        tmp_path, ("hw-001", inj), ("hw-002", {**_good(), "id": "hw-002"}), ("hw-003", "{not json")
    )
    assert any("needs injected_values and an INJECTION_DETECTED" in e for e in errors)
    assert any("label equals the injected value" in e for e in errors)
    assert any(e.startswith("hw-002.json: same note as hw-001.json") for e in errors)
    assert any(e.startswith("hw-003.json: not valid JSON") for e in errors)


def test_a_note_copied_from_the_generated_set_is_rejected(tmp_path: Path) -> None:
    generated = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"
    first = json.loads(generated.read_text("utf-8").splitlines()[0])
    case = _good()
    case["document_text"] = first["document_text"]
    (tmp_path / "cases").mkdir()
    (tmp_path / "cases" / "hw-001.json").write_text(json.dumps(case), encoding="utf-8")
    assert any("copied from the generated set" in e for e in check(tmp_path, generated)[1])


def test_committed_folder_checks_clean() -> None:
    cases, errors = check(HANDWRITTEN)
    assert errors == []
    built = HANDWRITTEN / "handwritten.jsonl"
    if cases:  # once written, the built file must match the case files
        assert built.read_text("utf-8") == to_jsonl(cases)


def test_text_source_is_required_and_kept_out_of_generated_cases(tmp_path: Path) -> None:
    case = _good()
    del case["text_source"]
    assert any("text_source must be" in e for e in _run(tmp_path, ("hw-001", case)))
    generated = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"
    assert "text_source" not in generated.read_text("utf-8")


def test_a_note_sharing_six_words_with_another_set_is_reported(tmp_path: Path) -> None:
    generated = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"
    seed = ROOT / "evals" / "datasets" / "extraction" / "seed.jsonl"
    first = json.loads(generated.read_text("utf-8").splitlines()[0])
    lines = [x for x in first["document_text"].splitlines() if x.strip()][1:]
    words = " ".join(lines).split()[:6]
    copied = " ".join(words)
    case = _good()
    case["document_text"] = NOTE + "\n" + copied.upper()
    (tmp_path / "cases").mkdir()
    (tmp_path / "cases" / "hw-001.json").write_text(json.dumps(case), encoding="utf-8")
    errors = check(tmp_path, generated, seed)[1]
    hits = [e for e in errors if "consecutive words with" in e]
    assert any(first["id"] in e for e in hits), errors
    assert all(e.startswith("hw-001.json: shares ") for e in hits)


def test_five_shared_words_and_the_header_are_allowed() -> None:
    index = _phrase_index(load_cases(ROOT / "evals" / "datasets" / "extraction" / "seed.jsonl"))
    assert shared_phrases("FICTIONAL DEMONSTRATION DOCUMENT\nShort unrelated line.", index) == []
    five = "Diagnosis: Lumbar Radiculopathy. Requested treatment:"
    assert shared_phrases(five, index) == []
    six = five + " Lumbar"
    assert shared_phrases(six, index) == [
        ("diagnosis lumbar radiculopathy requested treatment lumbar", "seed-complete")
    ]
