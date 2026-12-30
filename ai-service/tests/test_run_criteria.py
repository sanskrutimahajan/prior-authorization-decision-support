"""Scoring and the frozen split of the criteria dev runner (no model calls)."""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from app.config import Settings
from app.policy_rag.chunking import chunk_corpus
from app.policy_rag.corpus import POLICIES, load_json
from app.policy_rag.criteria import Citation, CriteriaResult, Criterion, PolicyRef
from app.schemas.extraction import RunInfo
from evals.run_criteria import (
    SPLITS,
    LabelsChanged,
    dev_policies,
    freeze,
    run,
    score,
    split_policies,
    summarize,
)
from evals.run_eval import TargetsError

LABELS = load_json(POLICIES / "criteria.json")["criteria"]
TEXT = {c.chunk_id: c.text for c in chunk_corpus()}
SETTINGS = Settings(_env_file=None)


def _criterion(name: str, chunk_id: str, **kw: object) -> Criterion:
    return Criterion(
        name=name,
        type=kw.get("type", "boolean"),  # type: ignore[arg-type]
        threshold=kw.get("threshold"),  # type: ignore[arg-type]
        unit=kw.get("unit"),  # type: ignore[arg-type]
        any_of_group=kw.get("group"),  # type: ignore[arg-type]
        qualifier=kw.get("qualifier"),  # type: ignore[arg-type]
        citation=Citation(
            doc_id="demo-payer-c_lesi_v1", chunk_id=chunk_id, section="Indications", quote="q"
        ),
        effective_date=date(2025, 10, 1),
        policy_version="1.0",
    )


def _result(criteria: list[Criterion]) -> CriteriaResult:
    return CriteriaResult(
        status="ok",
        policy=PolicyRef(
            doc_id="demo-payer-c_lesi_v1",
            payer="Demo Payer C",
            scenario="lumbar_esi",
            version="1.0",
            effective_date=date(2025, 10, 1),
        ),
        retrieved=[],
        criteria=criteria,
        unmapped=[],
        issues=[],
        errors=[],
        run=RunInfo(
            provider="azure",
            prompt_version="criteria_v1",
            prompt_sha256="x",
            model="m",
            deployment="d",
            attempts=1,
            prompt_tokens=1,
            completion_tokens=1,
            latency_ms=1.0,
            cost_usd=None,
        ),
    )


def test_score_counts_matches_thresholds_citations_and_groups() -> None:
    prefix = "demo-payer-c_lesi_v1:indications:"
    result = _result(
        [
            _criterion("imagingAvailable", prefix + "1",
                       qualifier="is concordant with the symptoms"),
            _criterion("symptomsDurationMonths", prefix + "2", type="min_number", threshold=2,
                       unit="months"),  # wrong threshold
            _criterion("conservativeTreatmentFailed", prefix + "1"),  # wrong chunk
            _criterion("physicalTherapyWeeks", prefix + "4a", type="min_number", threshold=6,
                       unit="weeks", group="4"),
            _criterion("functionalLimitation", prefix + "3"),  # not labelled
        ]
    )  # fmt: skip
    counts, rows = score(result, LABELS["demo-payer-c_lesi_v1"], TEXT)
    assert counts == {
        "labelled": 5,
        "extracted": 5,
        "matched": 4,
        "threshold_total": 2,
        "threshold_ok": 1,
        "citation_ok": 3,
        "group_ok": 4,
        "qualifier_total": 1,
        "qualifier_captured": 1,
    }
    by_name = {r["name"]: r for r in rows}
    assert by_name["medicationTrial"]["extracted"] is False
    assert by_name["functionalLimitation"]["labelled"] is False
    summary = summarize({"demo-payer-c_lesi_v1": counts})
    assert (summary["precision"], summary["recall"], summary["threshold_accuracy"]) == (
        0.8,
        0.8,
        0.5,
    )


def test_dev_split_is_frozen_and_disjoint_from_test() -> None:
    dev, _ = dev_policies()
    splits = load_json(SPLITS)["splits"]
    assert set(dev).isdisjoint(splits["test"])
    assert set(dev) | set(splits["test"]) == set(LABELS)


def test_changed_labels_stop_the_run_until_frozen_again(tmp_path: Path) -> None:
    root = tmp_path / "policies"
    root.mkdir()
    shutil.copy(POLICIES / "manifest.json", root)
    data = load_json(POLICIES / "criteria.json")
    data["criteria"]["demo-payer-a_lesi_v1"][0]["threshold"] = 99
    data["known_gaps"]["demo-payer-b_lesi_v1"][0]["description"] = "edited"
    (root / "criteria.json").write_text(json.dumps(data), encoding="utf-8")
    splits = tmp_path / "splits.json"
    shutil.copy(SPLITS, splits)
    with pytest.raises(LabelsChanged):
        dev_policies(splits, root)
    freeze("2026-12-28", splits, root)
    dev, labels = dev_policies(splits, root)
    assert labels["demo-payer-a_lesi_v1"][0]["threshold"] == 99 and dev
    assert load_json(splits)["frozen_on"] == "2026-12-28"


def test_test_split_verifies_and_includes_cms() -> None:
    test, labels = split_policies("test")
    assert "cms-L39240" in test and labels["cms-L39240"]


def test_test_run_needs_targets_and_runs_once(tmp_path: Path) -> None:
    no_targets = tmp_path / "targets.yaml"
    no_targets.write_text("milestones: {}\n", encoding="utf-8")
    with pytest.raises(TargetsError):
        run(1, 1, split="test", results_dir=tmp_path, targets_file=no_targets)
    (tmp_path / "2026-12-29_criteria_v2_x_test.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="already"):
        run(1, 1, split="test", results_dir=tmp_path)  # refused before any model call
