"""Retrieval eval (PLAN.md Phase 2, Task 7), offline: dataset contract, metrics, split gate."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest

from app.policy_rag.chunking import chunk_corpus
from evals import run_retrieval as rr
from evals.run_eval import TargetsError
from tests.test_policy_index import FakeEmbedder, _row

CHUNKS = {c.chunk_id: c for c in chunk_corpus()}


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def test_dataset_contract() -> None:
    questions = rr.load_questions()
    assert len(questions) == 40 and len({q["id"] for q in questions}) == 40
    grams = set()
    for c in CHUNKS.values():
        w = _words(c.text)
        grams |= {tuple(w[i : i + 6]) for i in range(len(w) - 5)}
    for q in questions:
        assert q["relevant"] and all(r in CHUNKS for r in q["relevant"]), q["id"]
        assert (q["payer"] is None) != (q["doc_id"] is None), q["id"]  # one filter, not both
        w = _words(q["question"])
        assert not {tuple(w[i : i + 6]) for i in range(len(w) - 5)} & grams, q["id"]
    manifest = json.loads(rr.SPLITS.read_text())
    assert sorted(manifest["splits"]["dev"] + manifest["splits"]["test"]) == sorted(
        q["id"] for q in questions
    )
    for split in ("dev", "test"):
        assert len(rr.split_questions(split)) == len(manifest["splits"][split])  # hashes verify


def test_metrics() -> None:
    assert rr.recall_at(["x", "a", "y", "z", "w", "b"], ["a", "b"]) == 0.5  # b is 6th
    assert rr.reciprocal_rank(["x", "a"], ["a", "b"]) == 0.5
    assert rr.reciprocal_rank(["x"] * 10 + ["a"], ["a"]) == 0.0  # beyond the top 10


def test_freeze_refuses_to_overwrite_and_split_detects_changes(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="--force"):
        rr.freeze("2026-12-29")
    manifest = json.loads(rr.SPLITS.read_text())
    manifest["labels_sha256"]["dev"] = "0" * 64
    changed = tmp_path / "splits.json"
    changed.write_text(json.dumps(manifest))
    with pytest.raises(SystemExit, match="changed"):
        rr.split_questions("dev", changed)


class PerQueryBackend:
    """Returns the relevant chunks of a question first, or nothing, by its search text."""

    def __init__(self, found: bool) -> None:
        self.by_text = {q["question"]: q["relevant"] for q in rr.load_questions()}
        self.found = found
        self.filters: list[str] = []

    def search(self, **kwargs: Any) -> Iterable[dict[str, Any]]:
        self.filters.append(kwargs["filter"])
        if not self.found:
            return []
        return [_row(CHUNKS[c], 1.0, 2.0) for c in self.by_text[kwargs["search_text"]]]

    def create_or_update_index(self, fields: list[dict[str, Any]]) -> None: ...

    def existing_hashes(self) -> dict[str, str]:
        return {}

    def upload(self, documents: list[dict[str, Any]]) -> None: ...

    def delete(self, keys: list[str]) -> None: ...


def test_run_scores_and_writes(tmp_path: Path) -> None:
    backend = PerQueryBackend(found=True)
    result = rr.run("dev", backend, FakeEmbedder(), semantic=True)
    assert result["summary"] == {"questions": 22, "recall_at_5": 1.0, "mrr_at_10": 1.0}
    assert result["embedding_calls"] == 22 and result["cost_usd"] is None
    assert any("doc_id eq 'cms-L39240'" in f for f in backend.filters)
    assert any("payer eq 'Demo Payer D'" in f and "2026-03-01" in f for f in backend.filters)
    assert result["targets"] is None  # dev runs are not checked against targets
    missed = rr.run("test", PerQueryBackend(found=False), FakeEmbedder(), semantic=True)
    assert missed["summary"]["recall_at_5"] == 0.0 and "none" not in rr.to_markdown(missed)
    assert [t["met"] for t in missed["targets"]["results"]] == [False, False]
    assert "NOT met" in rr.to_markdown(missed)
    no_targets = tmp_path / "targets.yaml"
    no_targets.write_text("milestones: {}\n")
    with pytest.raises(TargetsError):
        rr.run("test", PerQueryBackend(found=True), FakeEmbedder(), True, targets_file=no_targets)
    path = rr.write(missed, out_dir=tmp_path)
    assert path.name.endswith("_test.json") and path.with_suffix(".md").exists()
    with pytest.raises(SystemExit, match="already"):
        rr.write(missed, out_dir=tmp_path)
