"""Second scenario, knee MRI (PLAN.md Phase 2 Task 7): dataset, scope, validators, readiness.

No real model is called.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from app.config import Settings
from app.extraction.profiles import PROFILES
from app.extraction.scope import KNEE_MRI
from app.extraction.service import extract_evidence
from app.extraction.validators import EvidenceSchemaError, locate, validate_evidence
from app.llm import LLMReply
from app.readiness.engine import evaluate, labelled_policy
from app.schemas.evidence import (
    EVIDENCE_FIELDS,
    KNEE_EVIDENCE_FIELDS,
    KneeEvidenceExtraction,
    KneeValidatedEvidence,
)
from evals.dataset import ExtractionCase, KneeExpectedEvidence, load_cases
from evals.generators.knee import COUNTS, DEFAULT_SEED, generate
from evals.splits import ledger_path, verify
from tests.fakes import reply

DATA = Path(__file__).parents[1] / "evals" / "datasets" / "extraction" / "knee.jsonl"
CASES = load_cases(DATA)
KNEE = PROFILES["knee_mri"]


def _gold(case: ExtractionCase) -> dict[str, Any]:
    warnings = [w.model_dump(mode="json") for w in case.expected_warnings]
    return case.expected.model_dump(mode="json") | {"warnings": warnings}


# --- dataset ------------------------------------------------------------------------------------


def test_dataset_is_reproducible_and_frozen_before_any_run() -> None:
    assert [c.model_dump() for c in generate(DEFAULT_SEED)] == [c.model_dump() for c in CASES]
    manifest = verify(DATA)
    assert manifest["seed"] == DEFAULT_SEED and manifest["frozen_on"] == "2026-12-30"
    assert [h["frozen_on"] for h in manifest["history"]] == ["2026-12-29", "2026-12-30"]
    assert {s: manifest["splits"][s]["count"] for s in ("dev", "test")} == {"dev": 40, "test": 20}
    assert len(CASES) == sum(COUNTS.values()) == 60
    assert all(c.scenario == "knee_mri" and isinstance(c.expected, KneeExpectedEvidence)
               for c in CASES)  # fmt: skip


def test_test_split_used_at_most_once() -> None:
    path = ledger_path(DATA)
    milestones = (
        [json.loads(x)["milestone"] for x in path.read_text().splitlines()]
        if (path.exists())
        else []
    )
    assert milestones in ([], ["phase2_knee"])


def test_every_category_is_in_both_splits() -> None:
    for split in ("dev", "test"):
        assert {c.categories[0] for c in CASES if c.split == split} == set(COUNTS)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_gold_labels_pass_the_validators_unchanged(case: ExtractionCase) -> None:
    out = validate_evidence(_gold(case), case.document_text, KNEE.scope, KNEE.schema)
    assert out.issues == []
    got = out.evidence.model_dump(mode="json")
    assert sorted((w["code"], w["field"]) for w in got.pop("warnings")) == sorted(
        (w.code, w.field) for w in case.expected_warnings
    )
    assert got == case.expected.model_dump(mode="json")


def test_quotes_are_verbatim_and_units_never_converted() -> None:
    for case in CASES:
        for name in KNEE_EVIDENCE_FIELDS:
            ev = getattr(case.expected, name)
            assert (ev.value is None) == (ev.quote == "")
            if ev.value is not None:
                assert locate(ev.quote, case.document_text) is not None
        assert isinstance(case.expected, KneeExpectedEvidence)
        weeks, months = case.expected.kneePainWeeks, case.expected.kneePainMonths
        assert weeks.value is None or re.search(r"\bw(ee)?ks?\b", weeks.quote)
        assert months.value is None or "month" in months.quote
        assert weeks.value is None or months.value is None  # one unit per note


def test_label_balance_in_test() -> None:
    test = [c for c in CASES if c.split == "test"]
    for name in ("kneeXrayCompleted", "mechanicalSymptoms", "specialistEvaluation"):
        counts = Counter(getattr(c.expected, name).value for c in test)
        assert min(counts[True], counts[False], counts[None]) >= 2
    assert sum(c.expected.scopeMatch.value is False for c in test) >= 2


# --- scope and validators -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("diagnosis", "treatment", "match"),
    [
        ("Chronic right knee pain (M25.561)", "MRI of the right knee without contrast", True),
        ("Pain in left knee", "Left knee MRI", True),
        ("Bilateral knee pain (M25.569)", "Left knee MRI with and without contrast", True),
        ("Right knee osteoarthritis", "MRI of the right knee", False),
        ("Right knee pain", "Right knee MR arthrogram", False),
        ("Right knee pain", "X-ray of the right knee", False),
        ("History of right knee pain", "MRI of the right knee", False),
    ],
)
def test_knee_scope(diagnosis: str, treatment: str, match: bool) -> None:
    assert (
        KNEE_MRI.matches_diagnosis(diagnosis) and KNEE_MRI.matches_treatment(treatment)
    ) is match


def _answer(**fields: Any) -> dict[str, Any]:
    out: dict[str, Any] = {f: {"value": None, "quote": ""} for f in KNEE_EVIDENCE_FIELDS}
    for name, (value, quote) in fields.items():
        out[name] = {"value": value, "quote": quote}
    return out | {"warnings": []}


NOTE = "Diagnosis: Right knee pain.\nRequest: Right knee MRI.\nRight knee pain for 3 months.\n"


def test_knee_answer_validates_and_scope_is_recomputed() -> None:
    raw = _answer(
        diagnosis=("Right knee pain", "Diagnosis: Right knee pain."),
        treatment=("Right knee MRI", "Request: Right knee MRI."),
        kneePainMonths=(3, "Right knee pain for 3 months."),
    )
    out = validate_evidence(raw, NOTE, KNEE.scope, KNEE.schema)
    assert isinstance(out, KneeValidatedEvidence)
    assert out.evidence.scopeMatch.value is True and out.evidence.kneePainMonths.value == 3


def test_months_are_never_put_in_the_weeks_field() -> None:
    raw = _answer(kneePainWeeks=(12, "Right knee pain for 3 months."))
    out = validate_evidence(raw, NOTE, KNEE.scope, KneeEvidenceExtraction)
    assert out.evidence.kneePainWeeks.value is None
    assert ("number_not_supported_by_quote", "kneePainWeeks") in {
        (i.code, i.field) for i in out.issues
    }


def test_a_lumbar_answer_does_not_fit_the_knee_schema() -> None:
    lumbar: dict[str, Any] = {f: {"value": None, "quote": ""} for f in EVIDENCE_FIELDS} | {
        "warnings": []
    }
    with pytest.raises(EvidenceSchemaError):
        validate_evidence(lumbar, NOTE, KNEE.scope, KNEE.schema)


class _Model:
    def __init__(self, content: str) -> None:
        self.content = content
        self.schema_names: list[str] = []

    @property
    def deployment(self) -> str:
        return "fake-deployment"

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        self.schema_names.append(schema_name)
        assert "kneePainWeeks" in schema["properties"]
        return reply(self.content)


def test_service_uses_the_knee_schema_and_prompt() -> None:
    settings = Settings(llm_provider="local", local_llm_model="fake-deployment", _env_file=None)
    from app.extraction.prompts import load_prompt

    prompt = load_prompt(settings.prompts_dir, "extract_knee_v1")
    model = _Model(json.dumps(_answer()))
    out = extract_evidence(NOTE, model, settings, KNEE.scope, prompt, KNEE.schema)
    assert out.status == "ok" and isinstance(out.evidence, KneeEvidenceExtraction)
    assert model.schema_names == ["KneeEvidenceExtraction"]
    assert out.run.prompt_version == "extract_knee_v1"


# --- readiness ----------------------------------------------------------------------------------


def _validated(**fields: Any) -> KneeValidatedEvidence:
    raw: dict[str, Any] = {f: {"value": None, "quote": ""} for f in KNEE_EVIDENCE_FIELDS}
    raw["warnings"] = []
    for name, value in fields.items():
        raw[name] = {"value": value, "quote": "q"}
    return KneeValidatedEvidence.model_validate({"evidence": raw, "issues": []})


def test_payer_a_knee_reads_weeks() -> None:
    criteria, gaps = labelled_policy("demo-payer-a_knee-mri_v1")
    ev = _validated(
        kneeXrayCompleted=True, kneePainWeeks=8.0, physicalTherapyWeeks=6.0,
        internalDerangementExamFinding=True,
    )  # fmt: skip
    out = evaluate(criteria, ev, gaps)
    assert [c.status for c in out.criteria] == ["Met"] * 4
    assert out.status == "reviewer_check"  # K3 known gap


def test_payer_b_knee_reads_months_and_never_converts_weeks() -> None:
    criteria, gaps = labelled_policy("demo-payer-b_knee-mri_v1")
    flags = {"kneeXrayCompleted": True, "conservativeTreatmentFailed": True,
             "mechanicalSymptoms": True}  # fmt: skip
    months = evaluate(criteria, _validated(kneePainMonths=4.0, **flags), gaps)
    assert (months.status, months.percent) == ("ready", 100)
    weeks = evaluate(criteria, _validated(kneePainWeeks=16.0, **flags), gaps)
    duration = next(c for c in weeks.criteria if c.name == "kneePainDuration")
    assert duration.status == "Unclear" and "not converted" in duration.reason
    missing = evaluate(criteria, _validated(**flags), gaps)
    assert next(c for c in missing.criteria if c.name == "kneePainDuration").status == "Missing"


def test_payer_c_knee_or_group() -> None:
    criteria, gaps = labelled_policy("demo-payer-c_knee-mri_v1")
    ev = _validated(kneeXrayCompleted=True, kneePainWeeks=5.0, specialistEvaluation=True)
    out = evaluate(criteria, ev, gaps)
    assert (out.met, out.total, out.status) == (3, 3, "ready")


# --- runner -------------------------------------------------------------------------------------


def test_runner_uses_the_knee_profile_and_majority_baseline(tmp_path: Path) -> None:
    from datetime import UTC, date, datetime

    from evals.run_eval import render, run
    from evals.splits import freeze

    data = tmp_path / "knee.jsonl"
    dev = [c for c in CASES if c.split == "dev"][:3]
    data.write_text("".join(c.model_dump_json() + "\n" for c in dev), encoding="utf-8")
    freeze(data, DEFAULT_SEED, date(2026, 12, 29), "test copy")
    model = _Model(json.dumps(_answer()))
    settings = Settings(llm_provider="local", local_llm_model="fake-deployment", _env_file=None)
    report = run(
        data,
        "dev",
        settings,
        model,
        identity={
            "provider": "local",
            "deployment": "fake-deployment",
            "temperature": 0.0,
            "seed": 42,
        },
        cache_dir=tmp_path / "cache",
        now=datetime(2026, 12, 29, tzinfo=UTC),
    )
    assert report["run"]["prompt"]["version"] == "extract_knee_v4"
    section = report["sets"]["knee"]
    assert list(section["baselines"]) == ["majority-v1"]
    assert list(section["stages"]["validated"]["by_field"]) == list(KNEE_EVIDENCE_FIELDS)
    assert "majority validated" in render(report) and "regex" not in render(report).split("##")[1]
