"""The committed dataset matches its frozen split, and the freeze and test-run rules hold."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from evals.splits import SplitError, freeze, ledger_path, manifest_path, open_test_run, verify

ROOT = Path(__file__).parents[1]
DATA = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"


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


def test_no_test_run_has_been_recorded_yet() -> None:
    # Remove this test when the first milestone uses the test split.
    assert not ledger_path(DATA).exists()


def test_freeze_refuses_to_overwrite_without_force(tmp_path: Path) -> None:
    data = _copy(tmp_path)
    with pytest.raises(SplitError, match="--force"):
        freeze(data, 42, date(2027, 1, 1), "evals/generators/extraction.py")
    replaced = freeze(data, 42, date(2027, 1, 1), "evals/generators/extraction.py", force=True)
    assert replaced["frozen_on"] == "2027-01-01"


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
