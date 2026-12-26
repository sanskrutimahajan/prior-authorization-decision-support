"""The runner (`evals/run_eval.py`) with a fake model: gate, cache, caps and result format.

No real model is called: every test passes a fake model and a fixed model identity.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from app.config import Settings
from app.llm import LLMReply, LLMUnavailable
from app.schemas.evidence import EVIDENCE_FIELDS
from evals.dataset import load_cases
from evals.run_eval import (
    GuardedCachedModel,
    render,
    result_stem,
    run,
    slug,
    write,
)
from evals.splits import SplitError, freeze, ledger_path
from tests.fakes import reply

ROOT = Path(__file__).parents[1]
DATASETS = ROOT / "evals" / "datasets" / "extraction"
GENERATED = DATASETS / "generated.jsonl"
HANDWRITTEN = DATASETS / "handwritten" / "handwritten.jsonl"
IDENTITY = {"provider": "local", "deployment": "fake-deployment", "temperature": 0.0, "seed": 42}
NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
NULL_ANSWER = json.dumps(
    {**{f: {"value": None, "quote": ""} for f in EVIDENCE_FIELDS}, "warnings": []}
)


class AnswerModel:
    """Answers every call with the same JSON (or the scripted replies first)."""

    def __init__(self, scripted: list[LLMReply | Exception] | None = None) -> None:
        self.scripted = list(scripted or [])
        self.calls = 0

    @property
    def deployment(self) -> str:
        return "fake-deployment"

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        self.calls += 1
        if self.scripted:
            nxt = self.scripted.pop(0)
            if isinstance(nxt, Exception):
                raise nxt
            return nxt
        return reply(NULL_ANSWER)


def _settings() -> Settings:
    return Settings(llm_provider="local", local_llm_model="fake-deployment", _env_file=None)


def _small(tmp_path: Path, dev: int = 3, test: int = 2) -> Path:
    """A frozen copy of a few generated cases, so gate ledgers land in tmp_path."""
    cases = load_cases(GENERATED)
    chosen = [c for c in cases if c.split == "dev"][:dev] + [c for c in cases if c.split == "test"][
        :test
    ]
    data = tmp_path / "generated.jsonl"
    data.write_text("".join(c.model_dump_json() + "\n" for c in chosen), encoding="utf-8")
    freeze(data, 42, date(2026, 12, 25), "test copy")
    return data


TARGETS = """milestones:
  m1:
    - metric: accuracy_normalized
      stage: validated
      threshold: 0.8
      reason: test target
"""


def _run(data: Path, split: str, model: AnswerModel, tmp_path: Path, **kw: Any) -> dict[str, Any]:
    targets = tmp_path / "targets.yaml"
    if not targets.exists():
        targets.write_text(TARGETS, encoding="utf-8")
    kw.setdefault("targets_file", targets)
    return run(
        data,
        split,  # type: ignore[arg-type]
        _settings(),
        model,
        identity=IDENTITY,
        cache_dir=tmp_path / "cache",
        majority_data=GENERATED,
        now=NOW,
        **kw,
    )


def test_dev_run_records_identity_hashes_tokens_and_baselines(tmp_path: Path) -> None:
    model = AnswerModel()
    report = _run(_small(tmp_path), "dev", model, tmp_path)
    run_info, ds = report["run"], report["dataset"]
    assert model.calls == 3
    assert run_info["model"]["deployment"] == "fake-deployment"
    assert run_info["model"]["reported_by_api"] == ["fake-model-2026-01-01"]
    assert len(run_info["prompt"]["sha256"]) == 64 and run_info["prompt"]["version"] == "extract_v2"
    assert ds["set"] == "generated" and ds["split"] == "dev" and ds["cases_scored"] == 3
    assert len(ds["sha256"]) == 64 and len(ds["split_labels_sha256"]) == 64
    assert run_info["gate"] == {"split": "dev", "milestone": None, "test_split_run": False}
    assert run_info["tokens"]["total"] == 3 * 120 and run_info["cost_usd_total"] == 0.0
    assert run_info["date"] == "2026-12-26T12:00:00+00:00"
    assert "sha" in run_info["git"]
    section = report["sets"]["generated"]
    assert set(section["stages"]) == {"raw", "validated"}
    assert set(section["baselines"]) == {"regex-esi-v1", "majority-v1"}
    assert section["run"]["latency_ms"]["n"] == 3
    assert section["run"]["cost_usd_per_case"]["mean"] == 0.0


def test_test_split_needs_a_milestone_and_no_model_is_called(tmp_path: Path) -> None:
    data = _small(tmp_path)
    model = AnswerModel()
    with pytest.raises(SplitError, match="milestone"):
        _run(data, "test", model, tmp_path)
    assert model.calls == 0


def test_test_split_with_a_milestone_runs_once_and_says_so(tmp_path: Path) -> None:
    data = _small(tmp_path)
    report = _run(data, "test", AnswerModel(), tmp_path, milestone="m1")
    assert report["run"]["gate"] == {"split": "test", "milestone": "m1", "test_split_run": True}
    assert report["dataset"]["cases_scored"] == 2
    assert "m1" in ledger_path(data).read_text(encoding="utf-8")
    with pytest.raises(SplitError, match="already used"):
        _run(data, "test", AnswerModel(), tmp_path, milestone="m1")


def test_handwritten_set_needs_a_milestone_and_is_its_own_section(tmp_path: Path) -> None:
    data = tmp_path / HANDWRITTEN.name
    shutil.copy(HANDWRITTEN, data)
    shutil.copy(HANDWRITTEN.with_name("handwritten.split.json"), tmp_path)
    with pytest.raises(SplitError, match="milestone"):
        _run(data, "test", AnswerModel(), tmp_path)
    with pytest.raises(ValueError, match="no dev cases"):
        _run(data, "dev", AnswerModel(), tmp_path)
    report = _run(data, "test", AnswerModel(), tmp_path, milestone="m1")
    assert list(report["sets"]) == ["handwritten"]
    assert report["dataset"]["set"] == "handwritten"
    assert report["sets"]["handwritten"]["cases"] == 20


def test_a_second_run_is_served_from_the_cache(tmp_path: Path) -> None:
    data = _small(tmp_path)
    _run(data, "dev", AnswerModel(), tmp_path)
    model = AnswerModel()
    report = _run(data, "dev", model, tmp_path)
    assert model.calls == 0
    assert report["run"]["tokens"]["billed"] == 0
    assert report["run"]["tokens"]["from_cache"] == 3 * 120
    section_run = report["sets"]["generated"]["run"]
    assert section_run["cache_hits"] == 3 and section_run["latency_ms"]["n"] == 0
    assert all(c["cache_hit"] for c in report["run"]["cases"])


def test_another_prompt_version_misses_the_cache(tmp_path: Path) -> None:
    data = _small(tmp_path)
    _run(data, "dev", AnswerModel(), tmp_path)
    model = AnswerModel()
    _run(data, "dev", model, tmp_path, prompt_version="extract_v1")
    assert model.calls == 3


def test_cache_key_covers_prompt_model_and_input(tmp_path: Path) -> None:
    def key(parts: dict[str, Any], text: str) -> str:
        g = GuardedCachedModel(AnswerModel(), parts, tmp_path, 1, 1)
        return g.key([{"role": "user", "content": text}], {}, "S")

    base = {**IDENTITY, "prompt_version": "v2", "prompt_sha256": "a"}
    k = key(base, "note")
    assert k == key(dict(base), "note")
    assert k != key({**base, "prompt_version": "v3"}, "note")
    assert k != key({**base, "digest": "other"}, "note")
    assert k != key(base, "another note")


def test_call_cap_stops_cleanly_and_is_reported(tmp_path: Path) -> None:
    model = AnswerModel()
    report = _run(_small(tmp_path), "dev", model, tmp_path, max_calls=2)
    assert model.calls == 2
    assert report["run"]["caps"]["stopped"] == "max calls reached (2)"
    assert report["dataset"]["cases_scored"] == 2
    assert len(report["dataset"]["cases_not_run"]) == 1
    assert report["sets"]["generated"]["cases"] == 2
    assert "stopped early: max calls reached (2)" in render(report)


def test_token_cap_stops_before_the_next_call(tmp_path: Path) -> None:
    model = AnswerModel()
    report = _run(_small(tmp_path), "dev", model, tmp_path, max_tokens=200)
    assert model.calls == 2  # 120 tokens, then 240 >= 200 stops the third
    assert report["run"]["caps"]["stopped"].startswith("max tokens reached")


def test_unreachable_model_stops_the_run_cleanly(tmp_path: Path) -> None:
    model = AnswerModel([reply(NULL_ANSWER), LLMUnavailable("down")])
    report = _run(_small(tmp_path), "dev", model, tmp_path)
    assert report["run"]["caps"]["stopped"] == "model unavailable: down"
    assert report["dataset"]["cases_scored"] == 1


def test_retry_is_recorded_and_raw_is_the_final_answer(tmp_path: Path) -> None:
    model = AnswerModel([reply("not json")])
    report = _run(_small(tmp_path, dev=1), "dev", model, tmp_path)
    case = report["run"]["cases"][0]
    assert case["attempts"] == 2 and case["status"] == "ok"
    section_run = report["sets"]["generated"]["run"]
    assert section_run["schema_valid_before_retry"]["n"] == 0
    assert section_run["schema_valid_after_retry"]["n"] == 1


def test_worst_cases_list_wrong_fields_most_first(tmp_path: Path) -> None:
    report = _run(_small(tmp_path), "dev", AnswerModel(), tmp_path)
    worst = report["sets"]["generated"]["worst_cases"]
    counts = [w["wrong_fields"] for w in worst]
    assert counts == sorted(counts, reverse=True) and counts[0] > 0
    assert {"field", "label", "predicted"} <= set(worst[0]["errors"][0])


def test_result_files_are_named_and_rendered(tmp_path: Path) -> None:
    report = _run(_small(tmp_path), "dev", AnswerModel(), tmp_path)
    path = write(report, tmp_path / "results")
    assert path.name == "2026-12-26_extract_v2_fake-deployment_generated-dev.json"
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(report))
    md = path.with_suffix(".md").read_text(encoding="utf-8")
    for text in ("## generated", "model raw", "regex validated", "majority raw", "worst cases"):
        assert text in md
    assert slug("qwen2.5:7b-instruct") == "qwen2.5-7b-instruct"
    assert result_stem("2026-12-26", "extract_v2", "qwen2.5:7b-instruct", "generated", "dev") == (
        "2026-12-26_extract_v2_qwen2.5-7b-instruct_generated-dev"
    )


def test_milestone_run_needs_targets_and_records_their_hash(tmp_path: Path) -> None:
    import hashlib

    from evals.run_eval import TargetsError

    data = _small(tmp_path)
    model = AnswerModel()
    with pytest.raises(TargetsError, match="none found"):
        _run(data, "test", model, tmp_path, milestone="m1", targets_file=tmp_path / "no.yaml")
    with pytest.raises(TargetsError, match="no targets for milestone 'm2'"):
        _run(data, "test", model, tmp_path, milestone="m2")
    assert model.calls == 0 and not ledger_path(data).exists()  # refused before the gate
    report = _run(data, "test", model, tmp_path, milestone="m1")
    targets = report["run"]["targets"]
    assert targets["sha256"] == hashlib.sha256(TARGETS.encode("utf-8")).hexdigest()
    assert targets["targets"][0]["metric"] == "accuracy_normalized"
