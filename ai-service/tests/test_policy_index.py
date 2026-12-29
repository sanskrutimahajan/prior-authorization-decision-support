"""Policy search index (PLAN.md Phase 2, Task 3), offline: a fake index and a fake embedder."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any

import pytest

from app.policy_rag.chunking import Chunk, chunk_corpus
from app.policy_rag.index import (
    FIELDS,
    SEMANTIC_CONFIG,
    SEMANTIC_K,
    VECTOR_DIMENSIONS,
    build,
    chunk_id_of,
    content_hash,
    doc_key,
    in_force_filter,
    search,
)

CHUNKS = chunk_corpus()


class FakeEmbedder:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> tuple[list[list[float]], int]:
        self.calls.append(list(texts))
        return [[float(len(t))] * VECTOR_DIMENSIONS for t in texts], 10 * len(texts)


class FakeBackend:
    def __init__(self, rows: list[dict[str, Any]] | None = None) -> None:
        self.docs: dict[str, dict[str, Any]] = {}
        self.index_fields: list[dict[str, Any]] | None = None
        self.uploads = 0
        self.deletes = 0
        self.rows = rows or []
        self.search_kwargs: dict[str, Any] = {}

    def create_or_update_index(self, fields: list[dict[str, Any]]) -> None:
        self.index_fields = fields

    def existing_hashes(self) -> dict[str, str]:
        return {k: d["content_hash"] for k, d in self.docs.items()}

    def upload(self, documents: list[dict[str, Any]]) -> None:
        self.uploads += len(documents)
        for d in documents:
            self.docs[d["id"]] = d

    def delete(self, keys: list[str]) -> None:
        self.deletes += len(keys)
        for k in keys:
            del self.docs[k]

    def search(self, **kwargs: Any) -> Iterable[dict[str, Any]]:
        self.search_kwargs = kwargs
        return self.rows


def _field(name: str) -> dict[str, Any]:
    return next(f for f in FIELDS if f["name"] == name)


def test_index_fields() -> None:
    assert [f["name"] for f in FIELDS if f.get("key")] == ["id"]
    assert _field("embedding")["dimensions"] == VECTOR_DIMENSIONS == 1536
    assert _field("embed_text").get("searchable") is True
    assert not _field("text").get("searchable")  # citations return text; search reads embed_text
    for name in ("scenario", "payer", "effective_date", "superseded_on", "doc_id"):
        assert _field(name).get("filterable") is True


def test_keys_are_valid_and_round_trip() -> None:
    for c in CHUNKS:
        key = doc_key(c.chunk_id)
        assert re.fullmatch(r"[A-Za-z0-9_\-=]+", key) and not key.startswith("_")
        assert chunk_id_of(key) == c.chunk_id
    assert len({doc_key(c.chunk_id) for c in CHUNKS}) == len(CHUNKS)


def test_content_hash_covers_embed_text_and_metadata() -> None:
    chunk = CHUNKS[0]
    assert content_hash(chunk) == content_hash(chunk.model_copy())
    assert content_hash(chunk) != content_hash(chunk.model_copy(update={"embed_text": "x"}))
    assert content_hash(chunk) != content_hash(chunk.model_copy(update={"version": "9.9"}))


def test_first_build_embeds_and_uploads_every_chunk() -> None:
    backend, embedder = FakeBackend(), FakeEmbedder()
    report = build(backend, embedder, CHUNKS, max_embed_calls=5)
    assert backend.index_fields == FIELDS
    assert (report.chunks, report.embedded, report.uploaded) == (len(CHUNKS),) * 3
    assert report.embed_calls == len(embedder.calls) == 2  # 92 chunks in batches of 64
    assert [t for call in embedder.calls for t in call] == [c.embed_text for c in CHUNKS]
    doc = backend.docs[doc_key("demo-payer-c_lesi_v1:indications:4a")]
    assert doc["text"] == "4a. At least 6 weeks of physical therapy have been completed."
    assert doc["effective_date"] == "2025-10-01T00:00:00Z"
    assert len(doc["embedding"]) == VECTOR_DIMENSIONS


def test_second_build_changes_nothing() -> None:
    backend = FakeBackend()
    build(backend, FakeEmbedder(), CHUNKS, max_embed_calls=5)
    uploads = backend.uploads
    embedder = FakeEmbedder()
    report = build(backend, embedder, CHUNKS, max_embed_calls=5)
    assert (report.embedded, report.uploaded, report.deleted) == (0, 0, 0)
    assert report.unchanged == len(CHUNKS)
    assert embedder.calls == [] and backend.uploads == uploads


def test_changed_chunk_is_re_embedded_and_removed_chunk_deleted() -> None:
    backend = FakeBackend()
    build(backend, FakeEmbedder(), CHUNKS, max_embed_calls=5)
    edited = [
        c.model_copy(update={"embed_text": c.embed_text + " edited"}) if i == 0 else c
        for i, c in enumerate(CHUNKS[:-1])
    ]
    embedder = FakeEmbedder()
    report = build(backend, embedder, edited, max_embed_calls=5)
    assert (report.embedded, report.uploaded, report.deleted) == (1, 1, 1)
    assert embedder.calls == [[edited[0].embed_text]]
    assert doc_key(CHUNKS[-1].chunk_id) not in backend.docs
    assert len(backend.docs) == len(CHUNKS) - 1


def test_cap_is_checked_before_any_call() -> None:
    backend, embedder = FakeBackend(), FakeEmbedder()
    with pytest.raises(RuntimeError, match="cap is 1"):
        build(backend, embedder, CHUNKS, max_embed_calls=1)
    assert embedder.calls == [] and backend.docs == {}


def _in_force(chunk: Chunk, as_of: date) -> bool:
    """What `in_force_filter` asks the index for, in Python."""
    return chunk.effective_date <= as_of and (
        chunk.superseded_on is None or chunk.superseded_on > as_of
    )


def test_in_force_filter() -> None:
    assert in_force_filter("lumbar_esi", date(2026, 7, 1)) == (
        "scenario eq 'lumbar_esi' and effective_date le 2026-07-01T00:00:00Z and "
        "(superseded_on eq null or superseded_on gt 2026-07-01T00:00:00Z)"
    )
    assert in_force_filter("knee_mri", date(2026, 1, 1), payer="O'Brien Health").endswith(
        "and payer eq 'O''Brien Health'"
    )
    assert in_force_filter("lumbar_esi", date(2026, 1, 1), doc_id="cms-L39240").endswith(
        "and doc_id eq 'cms-L39240'"
    )


@pytest.mark.parametrize(
    ("as_of", "version"), [(date(2026, 6, 30), "1.0"), (date(2026, 7, 1), "2.0")]
)
def test_one_payer_d_version_is_in_force(as_of: date, version: str) -> None:
    payer_d = {c.version for c in CHUNKS if c.payer == "Demo Payer D" and _in_force(c, as_of)}
    assert payer_d == {version}


def _row(chunk: Chunk, score: float, reranker: float | None) -> dict[str, Any]:
    return {
        "chunk_id": chunk.chunk_id,
        "doc_id": chunk.doc_id,
        "payer": chunk.payer,
        "version": chunk.version,
        "effective_date": f"{chunk.effective_date.isoformat()}T00:00:00Z",
        "section_path": list(chunk.section_path),
        "start": chunk.start,
        "end": chunk.end,
        "text": chunk.text,
        "@search.score": score,
        "@search.reranker_score": reranker,
    }


def test_search_is_hybrid_semantic_and_returns_exact_text() -> None:
    chunk = next(c for c in CHUNKS if c.chunk_id == "demo-payer-c_lesi_v1:indications:4a")
    backend, embedder = FakeBackend([_row(chunk, 0.03, 2.5)]), FakeEmbedder()
    hits = search(
        backend, embedder, "physical therapy weeks", scenario="lumbar_esi", as_of=date(2026, 1, 1)
    )
    kw = backend.search_kwargs
    assert kw["search_text"] == "physical therapy weeks"
    assert kw["search_fields"] == ["embed_text"]
    assert kw["filter"] == in_force_filter("lumbar_esi", date(2026, 1, 1))
    assert kw["query_type"] == "semantic" and kw["semantic_configuration_name"] == SEMANTIC_CONFIG
    (vq,) = kw["vector_queries"]
    assert vq.fields == "embedding" and vq.k_nearest_neighbors == SEMANTIC_K
    assert embedder.calls == [["physical therapy weeks"]]
    (hit,) = hits
    assert hit.chunk_id == chunk.chunk_id and hit.text == chunk.text
    assert hit.effective_date == date(2025, 10, 1) and hit.reranker_score == 2.5


def test_search_without_semantic_ranker() -> None:
    chunk = CHUNKS[0]
    backend = FakeBackend([_row(chunk, 0.5, None)])
    hits = search(
        backend,
        FakeEmbedder(),
        "q",
        scenario="lumbar_esi",
        as_of=date(2026, 1, 1),
        payer="Demo Payer A",
        top=3,
        semantic=False,
    )
    kw = backend.search_kwargs
    assert "query_type" not in kw and "semantic_configuration_name" not in kw
    assert kw["vector_queries"][0].k_nearest_neighbors == 3 and kw["top"] == 3
    assert kw["filter"].endswith("payer eq 'Demo Payer A'")
    assert hits[0].reranker_score is None
