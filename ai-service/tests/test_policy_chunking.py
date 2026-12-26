"""Section-aware chunking of the policy corpus (PLAN.md Phase 2, Task 2)."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from app.policy_rag.chunking import (
    MAX_CHARS,
    PATH_SEPARATOR,
    Chunk,
    chunk_corpus,
    chunk_document,
    slugify,
)
from app.policy_rag.corpus import POLICIES, load_json

MANIFEST = {d["doc_id"]: d for d in load_json(POLICIES / "manifest.json")["documents"]}
CRITERIA: dict[str, list[dict[str, Any]]] = load_json(POLICIES / "criteria.json")["criteria"]


def _text(doc_id: str) -> str:
    path: str = MANIFEST[doc_id]["path"]
    return (POLICIES / path).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def chunks() -> list[Chunk]:
    return chunk_corpus()


def _of(chunks: list[Chunk], doc_id: str) -> list[Chunk]:
    return [c for c in chunks if c.doc_id == doc_id]


def test_every_document_is_chunked_with_unique_ids(chunks: list[Chunk]) -> None:
    assert {c.doc_id for c in chunks} == set(MANIFEST)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_chunk_text_is_the_stored_text_at_its_offsets(chunks: list[Chunk]) -> None:
    texts = {doc_id: _text(doc_id) for doc_id in MANIFEST}
    for c in chunks:
        assert c.text == texts[c.doc_id][c.start : c.end]
        assert c.text.strip() == c.text and c.text


def test_every_body_line_is_in_exactly_one_chunk(chunks: list[Chunk]) -> None:
    for doc_id in MANIFEST:
        text = _text(doc_id)
        body_start = text.index("\n## ") + 1
        covered = [0] * len(text)
        for c in _of(chunks, doc_id):
            for i in range(c.start, c.end):
                covered[i] += 1
        pos = 0
        for line in text.splitlines(keepends=True):
            body = line.rstrip("\n")
            if pos >= body_start and body.strip() and not body.startswith("## "):
                counts = set(covered[pos : pos + len(body)])
                assert counts == {1}, f"{doc_id}: {body[:50]!r} covered {counts}"
            pos += len(line)
        assert all(n <= 1 for n in covered), f"{doc_id}: chunks overlap"


def test_header_is_not_chunked(chunks: list[Chunk]) -> None:
    for c in chunks:
        assert "FICTIONAL DEMONSTRATION POLICY" not in c.text
        assert not c.text.startswith("# ")


def test_each_criterion_quote_lies_in_one_chunk_of_its_section(chunks: list[Chunk]) -> None:
    for doc_id, items in CRITERIA.items():
        for item in items:
            quote = " ".join(item["quote"].split())
            holders = [c for c in _of(chunks, doc_id) if quote in " ".join(c.text.split())]
            assert len(holders) == 1, f"{doc_id}/{item['name']}: in {len(holders)} chunks"
            assert holders[0].section_path[1] == item["section"]


def test_section_path_has_title_heading_and_item_label(chunks: list[Chunk]) -> None:
    for c in chunks:
        assert c.section_path[0] == MANIFEST[c.doc_id]["title"]
        assert 2 <= len(c.section_path) <= 3
        if len(c.section_path) == 3:
            assert c.text.startswith(f"{c.section_path[2]}. ")


def test_or_alternatives_are_separate_chunks_and_the_rule_is_kept(chunks: list[Chunk]) -> None:
    payer_c = _of(chunks, "demo-payer-c_lesi_v1")
    labels = [c.section_path[2:] for c in payer_c if c.section_path[1] == "Indications"]
    assert labels == [(), ("1",), ("2",), ("3",), ("4a",), ("4b",)]
    assert "at least one of criteria 4a or 4b" in payer_c[0].text


def test_restarted_sub_list_stays_with_its_item(chunks: list[Chunk]) -> None:
    limits = [c for c in _of(chunks, "cms-L39240") if c.section_path[1] == "Limitations"]
    assert [c.section_path[2] for c in limits] == [str(n) for n in range(1, 15)]
    item13 = next(c for c in limits if c.section_path[2] == "13")
    assert "1. Pain is severe enough" in item13.text
    assert "4. The primary care provider must be notified" in item13.text


def test_connectors_and_sub_items_stay_with_their_item(chunks: list[Chunk]) -> None:
    covered = [c for c in _of(chunks, "cms-L39240") if c.section_path[1] == "Covered Indications"]
    item1 = covered[0]
    assert item1.section_path[2] == "1"
    assert "\nAND\n" in item1.text and "Pain duration of at least four (4) weeks" in item1.text
    assert covered[-1].section_path[2:] == () and covered[-1].text.startswith("*Note:")


def test_text_after_a_list_is_its_own_chunk(chunks: list[Chunk]) -> None:
    trailing = [c for c in _of(chunks, "demo-payer-b_lesi_v1") if c.text.startswith("Imaging")]
    assert len(trailing) == 1
    assert trailing[0].section_path[1:] == ("Medical Necessity Criteria",)


def test_unnumbered_sections_are_grouped_under_the_size_limit(chunks: list[Chunk]) -> None:
    definitions = [c for c in _of(chunks, "cms-L39240") if c.section_path[1] == "Definitions"]
    assert len(definitions) > 1
    for c in definitions:
        assert len(c.text) <= MAX_CHARS or "\n" not in c.text


def test_metadata_comes_from_the_manifest(chunks: list[Chunk]) -> None:
    v1 = _of(chunks, "demo-payer-d_lesi_v1")[0]
    assert (v1.payer, v1.policy_number, v1.version) == ("Demo Payer D", "DPD-SPN-031", "1.0")
    assert v1.effective_date == date(2025, 1, 1)
    assert (v1.superseded_by_version, v1.superseded_on) == ("2.0", date(2026, 7, 1))
    v2 = _of(chunks, "demo-payer-d_lesi_v2")[0]
    assert (v2.version, v2.superseded_by_version, v2.superseded_on) == ("2.0", None, None)
    cms = _of(chunks, "cms-L39240")[0]
    assert (cms.source, cms.payer, cms.effective_date) == ("cms", None, date(2026, 4, 16))
    assert all(c.page is None for c in chunks)


def test_long_unnumbered_section_is_split() -> None:
    doc = {
        "doc_id": "x",
        "source": "synthetic",
        "scenario": "lumbar_esi",
        "title": "T",
        "effective_date": "2026-01-01",
    }
    line = "word " * 100  # 500 characters
    text = "# T\n## Notes\n" + "\n".join(line.strip() for _ in range(7)) + "\n"
    out = chunk_document(doc, text)
    assert [len(c.text.splitlines()) for c in out] == [3, 3, 1]
    assert all(len(c.text) <= MAX_CHARS for c in out)


def test_embed_text_is_the_path_then_the_exact_text(chunks: list[Chunk]) -> None:
    for c in chunks:
        prefix = PATH_SEPARATOR.join(c.section_path) + ": "
        assert c.embed_text.startswith(prefix)
        assert c.embed_text.endswith(c.text)
        assert c.embed_text == prefix + c.text
    item = next(c for c in chunks if c.chunk_id == "demo-payer-c_lesi_v1:indications:4a")
    path = ("Demo Payer C: Lumbar Epidural Steroid Injection Coverage", "Indications", "4a")
    assert item.embed_text.startswith(PATH_SEPARATOR.join(path) + ": 4a. ")
    assert PATH_SEPARATOR == " \u203a "


def test_chunk_ids_name_the_heading_and_item(chunks: list[Chunk]) -> None:
    ids = {c.chunk_id for c in chunks}
    assert {
        "demo-payer-c_lesi_v1:indications:intro",
        "demo-payer-c_lesi_v1:indications:4a",
        "demo-payer-c_lesi_v1:indications:4b",
        "demo-payer-b_lesi_v1:medical-necessity-criteria:notes",
        "demo-payer-b_lesi_v1:applicability",
        "cms-L39240:limitations:13",
        "cms-L39240:covered-indications:notes",
        "cms-L39240:definitions-p1",
        "cms-L39240:definitions-p2",
    } <= ids
    for c in chunks:
        heading = slugify(c.section_path[1])
        assert c.chunk_id.startswith(f"{c.doc_id}:{heading}")


def test_chunk_ids_are_identical_across_runs(chunks: list[Chunk]) -> None:
    assert [c.chunk_id for c in chunk_corpus()] == [c.chunk_id for c in chunks]


def test_chunk_ids_survive_a_change_in_an_unrelated_section() -> None:
    doc = MANIFEST["demo-payer-a_lesi_v1"]
    text = _text(doc["doc_id"])
    before = chunk_document(doc, text)
    edited = text.replace(
        "2. A predetermined series of injections is not covered.",
        "2. A predetermined series of injections is not covered under any circumstances.\n"
        "3. Injections at more than two levels in one session are not covered.",
    )
    assert edited != text
    after = chunk_document(doc, edited)

    def criteria_ids(cs: list[Chunk]) -> list[str]:
        return [c.chunk_id for c in cs if c.section_path[1] != "Exclusions"]

    assert criteria_ids(after) == criteria_ids(before)
    assert {c.chunk_id for c in before} < {c.chunk_id for c in after}


def test_more_than_one_note_in_a_section_gets_numbered_ids() -> None:
    doc = {
        "doc_id": "x",
        "source": "synthetic",
        "scenario": "lumbar_esi",
        "title": "T",
        "effective_date": "2026-01-01",
    }
    text = "# T\n## Criteria\nAll of:\n1. One.\nA note.\n2. Two.\nAnother note.\n"
    assert [c.chunk_id for c in chunk_document(doc, text)] == [
        "x:criteria:intro",
        "x:criteria:1",
        "x:criteria:notes",
        "x:criteria:2",
        "x:criteria:notes-2",
    ]


def test_slugify() -> None:
    assert slugify("Contractor Advisory Committee Meeting 2/11/2021") == (
        "contractor-advisory-committee-meeting-2-11-2021"
    )
    assert slugify("History/Background and/or General Information") == (
        "history-background-and-or-general-information"
    )
