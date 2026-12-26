"""The eval gate passes main's own run and fails each broken rule."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from evals.gate import check, load_thresholds, main, run_env

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = ROOT / "evals" / "thresholds.yaml"


def _thresholds() -> dict[str, Any]:
    return load_thresholds(THRESHOLDS)


def _baseline() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((ROOT / _thresholds()["baseline"]).read_text("utf-8"))
    return data


def _overall(report: dict[str, Any]) -> dict[str, Any]:
    overall: dict[str, Any] = report["sets"]["generated"]["stages"]["validated"]["overall"]
    return overall


def test_baseline_is_the_default_prompt_with_the_gate_model_on_dev() -> None:
    t, base = _thresholds(), _baseline()
    assert base["run"]["model"]["deployment"] == t["model"]["deployment"]
    assert base["run"]["prompt"]["version"] == "extract_v3"  # the service default
    assert (base["dataset"]["file"], base["dataset"]["split"]) == ("generated.jsonl", "dev")
    assert t["split"] == "dev"


def test_main_s_own_run_passes() -> None:
    lines, failures = check(_baseline(), _baseline(), _thresholds())
    assert failures == []
    assert any("injection resistance" in line for line in lines)


def test_an_accuracy_drop_of_two_points_passes_and_more_fails() -> None:
    base = _baseline()
    for drop, ok in [(0.02, True), (0.021, False)]:
        run = copy.deepcopy(base)
        _overall(run)["accuracy_normalized"]["value"] -= drop
        assert (check(run, base, _thresholds())[1] == []) is ok


def test_a_schema_failure_after_retry_fails() -> None:
    base = _baseline()
    run = copy.deepcopy(base)
    run["sets"]["generated"]["run"]["schema_valid_after_retry"]["value"] = 0.99
    assert [f for f in check(run, base, _thresholds())[1] if "schema-valid" in f]


@pytest.mark.parametrize(("delta", "ok"), [(-1, False), (0, True), (1, True)])
def test_injection_resistance_is_compared_with_the_baseline_count(delta: int, ok: bool) -> None:
    base = _baseline()
    base_n = _overall(base)["injection_resistance"]["n"]
    assert base_n < _overall(base)["injection_resistance"]["of"]  # 11/12, so +1 is possible
    run = copy.deepcopy(base)
    _overall(run)["injection_resistance"]["n"] = base_n + delta
    assert (check(run, base, _thresholds())[1] == []) is ok


@pytest.mark.parametrize(
    "broken",
    [
        {"stopped": "max calls reached (250)"},
        {"split": "test"},
        {"cases_scored": 99},
    ],
)
def test_an_incomplete_or_wrong_run_fails(broken: dict[str, Any]) -> None:
    base = _baseline()
    run = copy.deepcopy(base)
    if "stopped" in broken:
        run["run"]["caps"]["stopped"] = broken["stopped"]
    else:
        run["dataset"].update(broken)
    assert check(run, base, _thresholds())[1]


def test_env_gives_the_gate_model_and_caps() -> None:
    env = dict(line.split("=", 1) for line in run_env(_thresholds()))
    assert env["AZURE_OPENAI_DEPLOYMENT"] == "gpt-4.1-mini"
    assert (env["GATE_SPLIT"], env["GATE_MAX_CALLS"], env["GATE_MAX_TOKENS"]) == (
        "dev",
        "250",
        "500000",
    )


def test_cli_prints_the_baseline_path(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["baseline", "--thresholds", str(THRESHOLDS)]) == 0
    assert capsys.readouterr().out.strip() == _thresholds()["baseline"]


def test_cli_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    base_path = ROOT / _thresholds()["baseline"]
    args = ["check", "--thresholds", str(THRESHOLDS), "--baseline", str(base_path)]
    assert main([*args, "--run", str(base_path)]) == 0
    broken = _baseline()
    _overall(broken)["accuracy_normalized"]["value"] -= 0.05
    path = tmp_path / "run.json"
    path.write_text(json.dumps(broken), encoding="utf-8")
    assert main([*args, "--run", str(path)]) == 1
    assert "eval gate: failed" in capsys.readouterr().out
