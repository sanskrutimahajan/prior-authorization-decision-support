"""Criteria extraction (PLAN.md Phase 2, Task 4), offline: fake model, fake index, fake embedder."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

import pytest

from app.config import Settings
from app.extraction.prompts import load_prompt
from app.policy_rag.chunking import chunk_corpus
from app.policy_rag.criteria import (
    CRITERIA_PROMPT_VERSION,
    CRITERION_NAMES,
    CriteriaAnswer,
    PolicyNotFound,
    answer_schema,
    extract_criteria,
    find_policy,
    render_prompt,
    validate_answer,
)
from app.policy_rag.index import Hit, in_force_filter
from tests.fakes import FakeModel, reply
from tests.test_policy_index import FakeBackend, FakeEmbedder, _row

SETTINGS = Settings(_env_file=None, llm_provider="azure")
CHUNKS = {c.chunk_id: c for c in chunk_corpus()}
PAYER_C = [c for c in CHUNKS.values() if c.doc_id == "demo-payer-c_lesi_v1"]


def _hits(chunks: list[Any]) -> list[Hit]:
    return [
        Hit(
            chunk_id=c.chunk_id,
            doc_id=c.doc_id,
            payer=c.payer,
            version=c.version,
            effective_date=c.effective_date,
            section_path=c.section_path,
            start=c.start,
            end=c.end,
            text=c.text,
            score=0.5,
            reranker_score=2.0,
        )
        for c in chunks
    ]


def _entry(chunk_id: str, name: str, **kw: Any) -> dict[str, Any]:
    text = CHUNKS[chunk_id].text
    return {
        "name": name,
        "type": kw.get("type", "boolean"),
        "threshold": kw.get("threshold"),
        "unit": kw.get("unit"),
        "any_of_group": kw.get("any_of_group"),
        "qualifier": kw.get("qualifier"),
        "chunk_id": chunk_id,
        "quote": kw.get("quote", text),
    }


GOOD = {
    "criteria": [
        _entry("demo-payer-c_lesi_v1:indications:1", "imagingAvailable"),
        _entry(
            "demo-payer-c_lesi_v1:indications:2",
            "symptomsDurationMonths",
            type="min_number",
            threshold=3,
            unit="months",
        ),
        _entry("demo-payer-c_lesi_v1:indications:3", "conservativeTreatmentFailed"),
        _entry(
            "demo-payer-c_lesi_v1:indications:4a",
            "physicalTherapyWeeks",
            type="min_number",
            threshold=6,
            unit="weeks",
            any_of_group="4",
            quote="At least 6 weeks of physical therapy have been completed.",
        ),
        _entry("demo-payer-c_lesi_v1:indications:4b", "medicationTrial", any_of_group="4"),
    ],
    "unmapped": [],
}


def _validate(answer: dict[str, Any], hits: list[Hit] | None = None) -> Any:
    return validate_answer(
        CriteriaAnswer.model_validate(answer), "lumbar_esi", hits or _hits(PAYER_C)
    )


def test_valid_answer_is_kept_with_citations_from_the_chunk() -> None:
    criteria, unmapped, issues = _validate(GOOD)
    assert issues == [] and unmapped == []
    assert [c.name for c in criteria] == [e["name"] for e in GOOD["criteria"]]
    pt = criteria[3]
    assert (pt.threshold, pt.unit, pt.any_of_group) == (6, "weeks", "4")
    assert pt.citation.doc_id == "demo-payer-c_lesi_v1"
    assert pt.citation.section == "Indications"
    assert pt.citation.chunk_id == "demo-payer-c_lesi_v1:indications:4a"
    assert pt.effective_date == date(2025, 10, 1) and pt.policy_version == "1.0"


def _one(entry: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    criteria, _, issues = _validate({"criteria": [entry], "unmapped": []})
    return criteria, [i.code for i in issues]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"name": "kneeXrayCompleted"}, "unknown_name"),
        ({"chunk_id": "demo-payer-a_lesi_v1:coverage-criteria:2"}, "chunk_not_retrieved"),
        ({"quote": "2. Leg pain has lasted at least 3 months."}, "quote_not_in_chunk"),
        ({"type": "boolean", "threshold": 3, "unit": "months"}, "boolean_has_threshold"),
        ({"type": "boolean", "threshold": None, "unit": "months"}, "boolean_has_threshold"),
        ({"threshold": None}, "missing_threshold"),
        ({"unit": None}, "missing_threshold"),
        ({"threshold": -3}, "missing_threshold"),
        ({"threshold": 12}, "threshold_not_in_quote"),
    ],
)
def test_entry_breaking_a_rule_is_dropped(change: dict[str, Any], code: str) -> None:
    entry = {**GOOD["criteria"][1], **change}
    criteria, codes = _one(entry)
    assert criteria == [] and codes == [code]


def test_quote_whitespace_may_differ() -> None:
    entry = {**GOOD["criteria"][1], "quote": "2.  Radicular pain has lasted\nat least 3 months."}
    criteria, codes = _one(entry)
    assert codes == [] and len(criteria) == 1


def test_threshold_as_a_number_word_is_found() -> None:
    cms = [c for c in CHUNKS.values() if c.chunk_id == "cms-L39240:covered-indications:1"]
    entry = {
        "name": "symptomsDurationMonths",
        "type": "min_number",
        "threshold": 4,
        "unit": "weeks",
        "any_of_group": None,
        "qualifier": None,
        "chunk_id": "cms-L39240:covered-indications:1",
        "quote": "Pain duration of at least four (4) weeks",
    }
    criteria, _, issues = validate_answer(
        CriteriaAnswer.model_validate({"criteria": [entry], "unmapped": []}),
        "lumbar_esi",
        _hits(cms),
    )
    assert issues == [] and criteria[0].citation.section == "Covered Indications"
    words_only = {**entry, "quote": "at least four"}
    criteria, _, issues = validate_answer(
        CriteriaAnswer.model_validate({"criteria": [words_only], "unmapped": []}),
        "lumbar_esi",
        _hits(cms),
    )
    assert issues == [] and len(criteria) == 1


def test_qualifier_is_kept_when_it_is_part_of_the_quote() -> None:
    entry = {**GOOD["criteria"][0], "qualifier": "concordant with  the symptoms"}
    criteria, codes = _one(entry)
    assert codes == [] and criteria[0].qualifier == "concordant with  the symptoms"


def test_qualifier_outside_the_quote_is_removed_and_the_criterion_kept() -> None:
    entry = {**GOOD["criteria"][0], "qualifier": "within the last 6 months"}
    criteria, codes = _one(entry)
    assert codes == ["qualifier_not_in_quote"]
    assert len(criteria) == 1 and criteria[0].qualifier is None


def test_single_member_group_is_removed() -> None:
    answer = {"criteria": GOOD["criteria"][:4], "unmapped": []}  # 4a without 4b
    criteria, _, issues = _validate(answer)
    assert [i.code for i in issues] == ["single_member_group"]
    assert criteria[3].any_of_group is None and len(criteria) == 4


def test_unmapped_needs_a_verbatim_quote() -> None:
    limit = "demo-payer-c_lesi_v1:limitations:2"
    answer = {
        "criteria": [],
        "unmapped": [
            {"summary": "image guidance", "chunk_id": limit, "quote": CHUNKS[limit].text},
            {"summary": "made up", "chunk_id": limit, "quote": "Injections need ultrasound."},
        ],
    }
    _, unmapped, issues = _validate(answer)
    assert [u.summary for u in unmapped] == ["image guidance"]
    assert [i.code for i in issues] == ["quote_not_in_chunk"]


def test_schema_limits_names_to_the_scenario() -> None:
    for scenario, names in CRITERION_NAMES.items():
        schema = answer_schema(scenario)
        prop = schema["$defs"]["CriterionDraft"]["properties"]["name"]
        assert prop["enum"] == list(names)


def test_prompt_lists_names_and_chunks() -> None:
    prompt = load_prompt(SETTINGS.prompts_dir, CRITERIA_PROMPT_VERSION)
    text = render_prompt(prompt, "knee_mri", "knee pain", _hits(PAYER_C[:2]))
    assert "an MRI of the knee for knee pain" in text
    assert "- kneeXrayCompleted:" in text and "- imagingAvailable:" not in text
    assert f"[{PAYER_C[1].chunk_id}] Demo Payer C" in text
    assert "{" + "Chunks}" not in text


@pytest.mark.parametrize(
    ("payer", "as_of", "doc_id"),
    [
        ("Demo Payer D", date(2026, 6, 30), "demo-payer-d_lesi_v1"),
        ("Demo Payer D", date(2026, 7, 1), "demo-payer-d_lesi_v2"),
        ("CMS", date(2026, 12, 26), "cms-L39240"),
    ],
)
def test_find_policy_picks_the_one_in_force(payer: str, as_of: date, doc_id: str) -> None:
    assert find_policy(payer, "lumbar_esi", as_of).doc_id == doc_id


def test_find_policy_refuses_none_in_force() -> None:
    with pytest.raises(PolicyNotFound):
        find_policy("Demo Payer D", "lumbar_esi", date(2024, 12, 31))
    with pytest.raises(PolicyNotFound):
        find_policy("CMS", "knee_mri", date(2026, 12, 26))


def _run(replies: list[Any], as_of: date = date(2026, 1, 1)) -> tuple[Any, FakeModel, FakeBackend]:
    backend = FakeBackend([_row(c, 0.5, 2.0) for c in PAYER_C])
    model = FakeModel(replies)
    result = extract_criteria(
        "Demo Payer C",
        "lumbar_esi",
        "lumbar radiculopathy",
        as_of,
        model=model,
        backend=backend,
        embedder=FakeEmbedder(),
        settings=SETTINGS,
    )
    return result, model, backend


def test_extract_searches_the_policy_in_force_and_validates() -> None:
    result, model, backend = _run([reply(json.dumps(GOOD))])
    assert result.status == "ok" and result.policy.doc_id == "demo-payer-c_lesi_v1"
    assert backend.search_kwargs["filter"] == in_force_filter(
        "lumbar_esi", date(2026, 1, 1), doc_id="demo-payer-c_lesi_v1"
    )
    assert backend.search_kwargs["top"] == 10
    assert result.retrieved == [c.chunk_id for c in PAYER_C]
    assert len(result.criteria) == 5 and result.run.attempts == 1
    assert model.schemas[0] == answer_schema("lumbar_esi")


def test_broken_answer_is_retried_once() -> None:
    result, model, _ = _run([reply("not json"), reply(json.dumps(GOOD))])
    assert result.status == "ok" and result.run.attempts == 2
    assert "not valid JSON" in result.errors[0]
    assert "could not be used" in model.calls[1][-1]["content"]


def test_two_broken_answers_need_manual_entry() -> None:
    bad = json.dumps({"criteria": [{"name": "x"}], "unmapped": []})
    result, _, _ = _run([reply("not json"), reply(bad)])
    assert result.status == "needs_manual_entry"
    assert result.criteria == [] and len(result.errors) == 2
