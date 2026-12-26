"""The committed dataset matches its frozen split, and the freeze and test-run rules hold."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from evals.splits import (
    SplitError,
    freeze,
    ledger_path,
    manifest_path,
    model_results,
    open_test_run,
    results_dir,
    verify,
)

ROOT = Path(__file__).parents[1]
DATA = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"
HANDWRITTEN = ROOT / "evals" / "datasets" / "extraction" / "handwritten" / "handwritten.jsonl"


def _copy(tmp_path: Path) -> Path:
    data = tmp_path / DATA.name
    shutil.copy(DATA, data)
    shutil.copy(manifest_path(DATA), manifest_path(data))
    return data


def test_committed_dataset_matches_its_frozen_split() -> None:
    manifest = verify(DATA)
    assert manifest["frozen_on"] == "2026-12-25" and manifest["seed"] == 42
    assert {s: manifest["splits"][s]["count"] for s in ("dev", "test")} == {"dev": 100, "test": 50}
    assert not set(manifest["splits"]["dev"]["ids"]) & set(manifest["splits"]["test"]["ids"])


def _milestones(data: Path) -> list[str]:
    lines = ledger_path(data).read_text(encoding="utf-8").splitlines()
    return [json.loads(line)["milestone"] for line in lines if line]


def test_only_milestone_phase1_has_used_the_test_split() -> None:
    assert _milestones(DATA) == ["phase1"]


def test_committed_handwritten_set_matches_its_frozen_split() -> None:
    manifest = verify(HANDWRITTEN)
    assert manifest["frozen_on"] == "2026-12-25" and manifest["seed"] is None
    assert {s: manifest["splits"][s]["count"] for s in ("dev", "test")} == {"dev": 0, "test": 20}
    assert [h["reason"] for h in manifest["history"]] == ["initial freeze"]
    assert _milestones(HANDWRITTEN) == ["phase1"]


def test_results_dir_is_the_same_for_nested_datasets() -> None:
    assert results_dir(HANDWRITTEN) == results_dir(DATA) == (ROOT / "evals" / "results").resolve()


GEN = "evals/generators/extraction.py"


def test_committed_history_records_both_freezes() -> None:
    manifest = verify(DATA)
    first, refreeze = manifest["history"]
    assert first == {
        "frozen_on": "2026-12-25",
        "reason": "initial freeze, before any model run",
        "previous": None,
    }
    assert "MENTIONED_NO_VALUE" in refreeze["reason"]
    for split in ("dev", "test"):
        before, now = refreeze["previous"]["splits"][split], manifest["splits"][split]
        assert before["labels_sha256"] != now["labels_sha256"]  # labels changed
        assert before["documents_sha256"] == now["documents_sha256"]  # notes did not


def test_freeze_refuses_to_overwrite_without_force_and_reason(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    before = verify(data)
    with pytest.raises(SplitError, match="--force"):
        freeze(data, 42, date(2027, 1, 1), GEN)
    with pytest.raises(SplitError, match="--reason"):
        freeze(data, 42, date(2027, 1, 1), GEN, force=True, results=tmp_path)
    replaced = freeze(data, 42, date(2027, 1, 1), GEN, force=True, reason="test", results=tmp_path)
    assert replaced["frozen_on"] == "2027-01-01"
    assert replaced["history"][:-1] == before["history"]
    assert replaced["history"][-1]["reason"] == "test"
    assert replaced["history"][-1]["previous"]["dataset_sha256"] == before["dataset_sha256"]


def _result(path: Path, dataset: str, run: object) -> None:
    path.write_text(json.dumps({"dataset": {"file": dataset}, "run": run}), encoding="utf-8")


def test_model_results_are_runs_with_a_model_call_on_this_dataset(tmp_path: Path) -> None:
    _result(tmp_path / "baseline.json", DATA.name, None)  # baselines make no model call
    _result(tmp_path / "other.json", "handwritten.jsonl", {"cache_hits": 0})
    _result(tmp_path / "run.json", DATA.name, {"cache_hits": 0})
    (tmp_path / "notes.json").write_text("not json", encoding="utf-8")
    assert model_results(DATA, tmp_path) == [tmp_path / "run.json"]
    # the committed model runs are found; the baseline files (no model call) are not
    assert [p.name for p in model_results(DATA)] == [
        "2026-12-26_extract_v2_gpt-4.1-mini_generated-dev.json",
        "2026-12-26_extract_v2_gpt-4.1_generated-dev.json",
        "2026-12-26_extract_v2_qwen2.5-7b-instruct_generated-dev.json",
        "2026-12-26_extract_v3_gpt-4.1-mini_generated-dev.json",
        "2026-12-26_extract_v3_gpt-4.1-mini_generated-test.json",
    ]


def test_refreeze_after_a_model_result_needs_force_and_a_reason(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    results = tmp_path / "results"
    results.mkdir()
    _result(results / "2027-01-02_extract_v2_gpt.json", data.name, {"cache_hits": 0})
    for kwargs in ({}, {"force": True}, {"reason": "why"}):
        with pytest.raises(SplitError, match=r"model results exist.*2027-01-02_extract_v2_gpt"):
            freeze(data, 42, date(2027, 1, 3), GEN, results=results, **kwargs)
    m = freeze(data, 42, date(2027, 1, 3), GEN, force=True, reason="label fix", results=results)
    assert m["history"][-1]["model_results_existed"] == ["2027-01-02_extract_v2_gpt.json"]


def test_an_edited_label_fails_verification(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    lines = data.read_text(encoding="utf-8").splitlines()
    test_index = next(i for i, line in enumerate(lines) if json.loads(line)["split"] == "test")
    case = json.loads(lines[test_index])
    case["expected"]["physicalTherapyWeeks"] = {"value": None, "quote": ""}
    lines[test_index] = json.dumps(case, separators=(",", ":"))
    data.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(SplitError, match="test: labels_sha256 changed"):
        verify(data)


def test_a_moved_case_fails_verification(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    lines = data.read_text(encoding="utf-8").splitlines()
    case = json.loads(lines[0])
    case["split"] = "test" if case["split"] == "dev" else "dev"
    lines[0] = json.dumps(case, separators=(",", ":"))
    data.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(SplitError, match="ids changed"):
        verify(data)


def test_a_dataset_without_a_manifest_cannot_run(tmp_path: Path) -> None:
    data = tmp_path / DATA.name
    shutil.copy(DATA, data)
    with pytest.raises(SplitError, match="no frozen split"):
        open_test_run(data, "dev", None)


def test_dev_runs_need_no_milestone(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    open_test_run(data, "dev", None)
    assert not ledger_path(data).exists()


def test_test_runs_need_a_milestone_and_use_it_once(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    with pytest.raises(SplitError, match="--milestone"):
        open_test_run(data, "test", None)
    now = datetime(2027, 1, 2, 9, 0, tzinfo=UTC)
    open_test_run(data, "test", "phase1-final", now=now)
    entries = ledger_path(data).read_text(encoding="utf-8").splitlines()
    assert [json.loads(e) for e in entries] == [
        {"milestone": "phase1-final", "opened_at": "2027-01-02T09:00:00+00:00"}
    ]
    with pytest.raises(SplitError, match="already used"):
        open_test_run(data, "test", "phase1-final")
    open_test_run(data, "test", "phase2-final")
