"""Extraction with a scripted fake model: grounding, normalization, repair, merge, validations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from priorauth.extraction.extract import (
    ExtractionConfig,
    extract_case,
    extract_document,
    ground,
    merge,
    render_prompt,
    run_validations,
)
from priorauth.extraction.schema import field_instructions, fields_for, output_model, output_schema
from priorauth.ingest.pdf import IngestedDocument, PageText
from priorauth.llm.cache import CachedProvider
from priorauth.schemas.extraction import DocumentExtraction, ExtractedValue, FieldResult
from priorauth.schemas.fields import FieldSet

FIELDSET = FieldSet.model_validate(
    {
        "fieldset_version": "test-v1",
        "fields": [
            {
                "id": "visit_date",
                "type": "date",
                "description": "Visit date.",
                "doc_types": ["note"],
            },
            {
                "id": "test_date",
                "type": "date",
                "description": "Test date.",
                "doc_types": ["note", "report"],
            },
            {
                "id": "score",
                "type": "number",
                "description": "Score.",
                "doc_types": ["report"],
                "unit": "points",
                "unit_aliases": {"points": 1, "pts": 1},
                "plausible_range": [0, 100],
            },
            {
                "id": "kind",
                "type": "category",
                "description": "Kind.",
                "doc_types": ["report"],
                "categories": {"alpha": ["type a"], "beta": []},
            },
            {
                "id": "signs",
                "type": "findings",
                "description": "Signs.",
                "doc_types": ["note"],
                "categories": {"cough": [], "fever": []},
                "assertions": ["present", "negated"],
            },
        ],
        "validations": [
            {
                "id": "visit_before_test",
                "type": "date_order",
                "earlier": "visit_date",
                "later": "test_date",
                "kind": "criterion_requirement",
                "criterion": "X-01",
                "description": "Visit before test.",
            },
        ],
    }
)
TEMPLATE = "Type: {document_type}\nFields:\n{field_instructions}\nDoc:\n{document}"


class FakeLLM:
    model_name = "fake"

    def __init__(self, replies: list[str]) -> None:
        self.replies = replies
        self.prompts: list[str] = []
        self.schemas: list[dict[str, Any]] = []

    def model_digest(self) -> str:
        return "sha256:fake"

    def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
        self.prompts.append(prompt)
        self.schemas.append(schema)
        return self.replies.pop(0)


def _doc(doc_id: str, doc_type: str, *pages: str) -> IngestedDocument:
    return IngestedDocument(
        doc_id=doc_id,
        doc_type=doc_type,
        source_sha256="x",
        pages=[PageText(page=i, text=t, method="text_layer") for i, t in enumerate(pages, 1)],
    )


def _cfg(repairs: int = 1) -> ExtractionConfig:
    return ExtractionConfig(FIELDSET, TEMPLATE, "extract-test", repairs, 30)


def _s(found: bool = False, value: str = "", page: int = 0, quote: str = "") -> dict[str, Any]:
    return {"found": found, "value": value, "page": page, "quote": quote}


NOTE = _doc(
    "note_1", "note", "Visit date: 03/01/2026\nDenies fever. Has a cough.", "Test on 03/09/2026."
)
REPORT = _doc("report_1", "report", "Test date: 2026-03-09\nScore: 42 pts (type A)")


def _note_reply(**over: Any) -> str:
    reply: dict[str, Any] = {
        "visit_date": _s(True, "03/01/2026", 1, "Visit date: 03/01/2026"),
        "test_date": _s(True, "03/09/2026", 1, "Test on 03/09/2026."),  # wrong page -> corrected
        "signs": {
            "items": [
                {"item": "fever", "assertion": "negated", "page": 1, "quote": "Denies fever."},
                {"item": "cough", "assertion": "present", "page": 1, "quote": "Has a cough."},
                {"item": "cough", "assertion": "negated", "page": 1, "quote": "no cough at all"},
                {"item": "cough", "assertion": "present", "page": 0, "quote": ""},
                {"item": "rash", "assertion": "present", "page": 1, "quote": "Has a cough."},
                {"item": "fever", "assertion": "present", "page": 1, "quote": "Has a cough."},
            ]
        },
    }
    reply.update(over)
    return json.dumps(reply)


def test_schema_and_instructions_follow_the_field_config() -> None:
    note_fields = fields_for(FIELDSET, "note")
    assert [f.id for f in note_fields] == ["visit_date", "test_date", "signs"]
    schema = output_schema(fields_for(FIELDSET, "report"))
    assert schema["required"] == ["test_date", "score", "kind"]
    assert schema["properties"]["kind"]["properties"]["value"]["enum"] == ["", "alpha", "beta"]
    item = output_schema(note_fields)["properties"]["signs"]["properties"]["items"]["items"]
    assert item["properties"]["assertion"]["enum"] == ["present", "negated"]
    model = output_model(note_fields)
    model.model_validate_json(_note_reply())
    with pytest.raises(ValueError):
        model.model_validate_json(json.dumps({"visit_date": _s()}))
    text = field_instructions(fields_for(FIELDSET, "report") + note_fields)
    assert "Allowed values: `alpha`, `beta`." in text and "Assertion for each: `present`" in text
    prompt = render_prompt(TEMPLATE, NOTE, note_fields)
    assert "[Page 2]\nTest on 03/09/2026." in prompt and "Type: note" in prompt


def test_document_extraction_grounds_and_rejects() -> None:
    llm = FakeLLM([_note_reply()])
    d = extract_document(NOTE, llm, _cfg())
    assert (d.attempts, d.model_output_valid) == (1, True)
    by = {(v.field_id, v.raw, v.assertion): v for v in d.values}
    visit = by[("visit_date", "03/01/2026", None)]
    assert visit.status == "found" and visit.value == "2026-03-01"
    assert (
        visit.evidence
        and NOTE.pages[0].text[visit.evidence.start : visit.evidence.end]
        == "Visit date: 03/01/2026"
    )
    test = by[("test_date", "03/09/2026", None)]
    assert (
        test.value == "2026-03-09" and test.flags == ["page_corrected"] and test.evidence.page == 2
    )  # type: ignore[union-attr]
    signs = [v for v in d.values if v.field_id == "signs"]
    assert [(v.status, v.value, v.flags) for v in signs] == [
        ("found", "fever", []),
        ("found", "cough", []),
        ("not_found", None, ["ungrounded"]),
        ("not_found", None, ["no_quote"]),
        ("not_found", None, ["invalid_item"]),
        ("not_found", None, ["item_not_in_quote"]),
    ]


@pytest.mark.parametrize(
    ("reply", "flags"),
    [
        (_s(True, "2026-03-09", 1, "Test date: 2026-03-10"), ["ungrounded"]),
        (_s(True, "2026-03-09", 1, "Score: 42 pts"), ["value_not_in_quote"]),
        (_s(True, "soon", 1, "Test date: 2026-03-09"), ["unparseable"]),
        (_s(True, "", 1, "Test date: 2026-03-09"), ["found_without_value_or_quote"]),
        (_s(False), []),
    ],
)
def test_scalar_rejections(reply: dict[str, Any], flags: list[str]) -> None:
    body = {"test_date": reply, "score": _s(True, "420 pts", 1, "Score: 42 pts"), "kind": _s()}
    d = extract_document(REPORT, FakeLLM([json.dumps(body)]), _cfg())
    test = next(v for v in d.values if v.field_id == "test_date")
    assert (test.status, test.flags) == ("not_found", flags)
    score = next(v for v in d.values if v.field_id == "score")
    assert (score.status, score.flags) == ("not_found", ["out_of_range"])


def test_repair_then_give_up() -> None:
    good = json.dumps(
        {
            "test_date": _s(),
            "score": _s(True, "42 pts", 1, "Score: 42 pts"),
            "kind": _s(True, "alpha", 1, "(type A)"),
        }
    )
    llm = FakeLLM(["not json", good])
    d = extract_document(REPORT, llm, _cfg())
    assert (d.attempts, d.model_output_valid) == (2, True)
    assert "did not match the required JSON format" in llm.prompts[1]
    assert next(v for v in d.values if v.field_id == "kind").value == "alpha"
    d = extract_document(REPORT, FakeLLM(["{}", "{}"]), _cfg())
    assert (d.attempts, d.model_output_valid) == (2, False)
    assert all(v.flags == ["invalid_model_output"] and v.status == "not_found" for v in d.values)
    d = extract_document(_doc("x_1", "other", "text"), FakeLLM([]), _cfg())
    assert d.values == [] and d.attempts == 0


def _v(field: str, doc: str, value: Any, assertion: str | None = None) -> ExtractedValue:
    from priorauth.schemas.extraction import Evidence

    return ExtractedValue(
        field_id=field,
        doc_id=doc,
        status="found",
        raw=str(value),
        value=value,
        assertion=assertion,
        evidence=Evidence(doc_id=doc, page=1, start=0, end=1, quote="x"),
    )  # type: ignore[arg-type]


def _docx(*values: ExtractedValue) -> DocumentExtraction:
    return DocumentExtraction(
        doc_id="d",
        doc_type="note",
        fields_requested=[],
        values=list(values),
        model_output_valid=True,
        attempts=1,
    )


def test_merge_and_validations() -> None:
    fields = merge(
        FIELDSET,
        [
            _docx(
                _v("visit_date", "a", "2026-03-01"),
                _v("score", "a", 42.0),
                _v("signs", "a", "cough", "present"),
            ),
            _docx(
                _v("visit_date", "b", "2026-03-01"),
                _v("score", "b", 41.0),
                _v("signs", "b", "cough", "negated"),
                _v("kind", "b", "Alpha"),
                _v("kind", "b", "alpha"),
            ),
        ],
    )
    by = {f.field_id: f for f in fields}
    assert (by["visit_date"].status, by["visit_date"].values) == ("found", ["2026-03-01"])
    assert (by["score"].status, by["score"].values) == ("conflicting", [42.0, 41.0])
    assert by["kind"].status == "found"  # case-insensitive text match
    assert by["test_date"].status == "not_found"
    assert by["signs"].values == ["cough|negated", "cough|present"]
    assert "assertion_conflict:cough" in by["signs"].flags

    def res(visit: list[str], test: list[str]) -> str:
        fr = [
            FieldResult(
                field_id="visit_date", status="found" if visit else "not_found", values=visit
            ),  # type: ignore[arg-type]
            FieldResult(field_id="test_date", status="found" if test else "not_found", values=test),
        ]  # type: ignore[arg-type]
        return run_validations(FIELDSET, fr)[0].status

    assert res(["2026-03-01"], ["2026-03-09"]) == "pass"
    assert res(["2026-03-10"], ["2026-03-09"]) == "fail"
    assert res(["2026-03-09"], ["2026-03-09"]) == "not_evaluable"
    assert res([], ["2026-03-09"]) == "not_evaluable"
    # dates compare as dates: as strings "2026-12-01" < "2026-3-09" would wrongly pass
    assert res(["2026-12-01"], ["2026-3-09"]) == "not_evaluable"
    assert res(["03/01/2026"], ["2026-03-09"]) == "not_evaluable"


def test_extract_case_and_cache(tmp_path: Path) -> None:
    report = json.dumps(
        {
            "test_date": _s(True, "2026-03-09", 1, "Test date: 2026-03-09"),
            "score": _s(True, "42 pts", 1, "Score: 42 pts"),
            "kind": _s(True, "alpha", 1, "type A"),
        }
    )
    inner = FakeLLM([_note_reply(), report])
    cached = CachedProvider(inner, tmp_path, "extract-test", {"temperature": 0})
    case = extract_case("c1", [NOTE, REPORT], cached, _cfg())
    assert case.model_digest == "sha256:fake" and case.prompt_version == "extract-test"
    assert case.field("test_date").values == ["2026-03-09"] and case.field("score").values == [42.0]
    assert case.validations[0].status == "pass"
    again = extract_case("c1", [NOTE, REPORT], cached, _cfg())  # replies list is empty: cache only
    assert again == case and (cached.hits, cached.misses) == (2, 2)


def test_disabled_cache_always_calls_the_model(tmp_path: Path) -> None:
    inner = FakeLLM([_note_reply(), _note_reply()])
    off = CachedProvider(inner, tmp_path, "extract-test", enabled=False)
    first = extract_case("c1", [NOTE], off, _cfg())
    second = extract_case("c1", [NOTE], off, _cfg())  # both replies consumed: no cache read
    assert first == second and (off.hits, off.misses) == (0, 2)
    assert list(tmp_path.iterdir()) == []  # and nothing written


def test_ground_prefers_stated_page() -> None:
    doc = _doc("d", "note", "same text", "same text")
    ev, flags = ground("same text", 2, doc)
    assert ev and ev.page == 2 and flags == []
    assert ground("missing", 1, doc) == (None, ["ungrounded"])


def test_failed_model_call_flags_the_document() -> None:
    from priorauth.llm.base import LLMError

    class Broken(FakeLLM):
        def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
            raise LLMError("timed out")

    d = extract_document(REPORT, Broken([]), _cfg())
    assert d.model_output_valid is False and d.attempts == 0
    assert {v.field_id for v in d.values} == {"test_date", "score", "kind"}
    assert all(v.status == "not_found" and v.flags == ["model_call_failed"] for v in d.values)


# Output schema version 2: "mentioned without a usable value" (ADR 027)

UNDATED = _doc("note_2", "note", "Visit date: (not recorded)\nHas a cough.", "Test on 03/09/2026.")


def _v2(
    status: str = "not_found", value: str = "", page: int = 0, quote: str = ""
) -> dict[str, Any]:
    return {"status": status, "value": value, "page": page, "quote": quote}


def _v2_cfg() -> ExtractionConfig:
    return ExtractionConfig(FIELDSET, TEMPLATE, "extract-test", 1, 30, output_schema_version=2)


def test_v2_schema_has_a_status_enum_and_v1_is_unchanged() -> None:
    fields = fields_for(FIELDSET, "report")
    v1 = output_schema(fields)["properties"]["test_date"]
    v2 = output_schema(fields, 2)["properties"]["test_date"]
    assert v1["required"] == ["found", "value", "page", "quote"]
    assert v2["required"] == ["status", "value", "page", "quote"]
    assert v2["properties"]["status"]["enum"] == ["found", "mentioned_without_value", "not_found"]
    assert output_schema(fields, 2)["properties"]["kind"]["properties"]["value"]["enum"][0] == ""
    with pytest.raises(ValueError, match="unknown output schema version"):
        output_schema(fields, 3)
    with pytest.raises(ValueError):
        output_model(fields, 2).model_validate_json(
            json.dumps({"test_date": _s(), "score": _s(), "kind": _s()})
        )


@pytest.mark.parametrize(
    ("reply", "status", "flags"),
    [
        (_v2("mentioned_without_value", "", 1, "Visit date: (not recorded)"), "unusable", []),
        (
            _v2("mentioned_without_value", "", 2, "Visit date: (not recorded)"),
            "unusable",
            ["page_corrected"],
        ),
        (
            _v2("mentioned_without_value", "03/01/2026", 1, "Visit date: (not recorded)"),
            "not_found",
            ["unusable_with_value"],
        ),
        (_v2("mentioned_without_value", "", 1, ""), "not_found", ["unusable_without_quote"]),
        (
            _v2("mentioned_without_value", "", 1, "Visit was on Monday"),
            "not_found",
            ["unusable_ungrounded"],
        ),
        (_v2("not_found"), "not_found", []),
    ],
)
def test_v2_unusable_needs_a_grounded_quote_and_no_value(
    reply: dict[str, Any], status: str, flags: list[str]
) -> None:
    body = {
        "visit_date": reply,
        "test_date": _v2("found", "03/09/2026", 2, "Test on 03/09/2026."),
        "signs": {"items": []},
    }
    llm = FakeLLM([json.dumps(body)])
    d = extract_document(UNDATED, llm, _v2_cfg())
    assert "status" in llm.schemas[0]["properties"]["visit_date"]["properties"]
    visit = next(v for v in d.values if v.field_id == "visit_date")
    assert (visit.status, visit.flags, visit.value) == (status, flags, None)
    if status == "unusable":
        assert visit.evidence and visit.evidence.quote == "Visit date: (not recorded)"
    test = next(v for v in d.values if v.field_id == "test_date")
    assert (test.status, test.value) == ("found", "2026-03-09")


def test_unusable_schema_rules() -> None:
    ev = {"doc_id": "d", "page": 1, "start": 0, "end": 1, "quote": "x"}
    ExtractedValue(field_id="visit_date", doc_id="d", status="unusable", evidence=ev)
    with pytest.raises(ValueError, match="unusable needs evidence"):
        ExtractedValue(field_id="visit_date", doc_id="d", status="unusable")
    with pytest.raises(ValueError, match="unusable needs evidence"):
        ExtractedValue(field_id="visit_date", doc_id="d", status="unusable", value="x", evidence=ev)
    with pytest.raises(ValueError, match="carries no values"):
        FieldResult(field_id="visit_date", status="unusable", values=["x"], evidence=[ev])
    with pytest.raises(ValueError, match="unusable needs evidence"):
        FieldResult(field_id="visit_date", status="unusable")


def test_merge_prefers_a_value_over_an_unusable_mention() -> None:
    def doc(doc_id: str, *values: ExtractedValue) -> DocumentExtraction:
        return DocumentExtraction(
            doc_id=doc_id,
            doc_type="note",
            fields_requested=["visit_date"],
            values=list(values),
            model_output_valid=True,
            attempts=1,
        )

    ev = {"doc_id": "a", "page": 1, "start": 0, "end": 5, "quote": "Visit"}
    unusable = ExtractedValue(field_id="visit_date", doc_id="a", status="unusable", evidence=ev)
    found = ExtractedValue(
        field_id="visit_date",
        doc_id="b",
        status="found",
        value="2026-03-01",
        evidence={**ev, "doc_id": "b"},
    )
    only = {r.field_id: r for r in merge(FIELDSET, [doc("a", unusable)])}["visit_date"]
    assert only.status == "unusable" and only.values == [] and only.evidence[0].doc_id == "a"
    both = {r.field_id: r for r in merge(FIELDSET, [doc("a", unusable), doc("b", found)])}
    assert both["visit_date"].status == "found"
    assert [e.doc_id for e in both["visit_date"].evidence] == ["b"]
    checks = run_validations(FIELDSET, merge(FIELDSET, [doc("a", unusable)]))
    assert checks[0].status == "not_evaluable" and "visit_date: unusable" in checks[0].detail


def test_extract_case_records_the_output_schema_version() -> None:
    body = {
        "visit_date": _v2("mentioned_without_value", "", 1, "Visit date: (not recorded)"),
        "test_date": _v2(),
        "signs": {"items": []},
    }
    case = extract_case("c", [UNDATED], FakeLLM([json.dumps(body)]), _v2_cfg())
    assert case.output_schema_version == 2 and case.field("visit_date").status == "unusable"
