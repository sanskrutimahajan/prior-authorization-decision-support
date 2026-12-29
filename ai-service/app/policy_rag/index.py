"""The policy chunks in Azure AI Search: index schema, idempotent build and hybrid search.

PLAN.md Phase 2, Task 3. Each chunk from `chunking.py` becomes one search document:
- `embed_text` (section path + text) is what is embedded and what keyword search reads;
  `text` is stored for citations but not searched, so a citation is always the exact stored text.
- The document key is the chunk id in URL-safe Base64: Azure AI Search keys allow only letters,
  digits, `-`, `_` and `=` (https://learn.microsoft.com/rest/api/searchservice/naming-rules), and
  chunk ids contain `:`. The readable id is kept in `chunk_id`. A chunk id is ASCII, so its first
  Base64 character is never `_`, which a key may not start with.
- `content_hash` is the SHA-256 of `embed_text` and the chunk's metadata. `build` embeds and
  uploads only chunks whose hash changed, and deletes documents whose chunk no longer exists, so
  a second run with no change makes no embedding call and no upload.

`search` runs keyword search on `embed_text` and vector search on `embedding` in one request
(hybrid), re-ranked by the semantic ranker when `semantic` is true, and returns only chunks of
policies in force on `as_of`: effective on or before it and not superseded by then.

    uv run python -m app.policy_rag.index build
    uv run python -m app.policy_rag.index search "physical therapy weeks" --scenario lumbar_esi
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

from app.config import Settings, get_settings
from app.policy_rag.chunking import PATH_SEPARATOR, Chunk, chunk_corpus

VECTOR_DIMENSIONS = 1536  # text-embedding-3-small
EMBED_BATCH = 64
SEMANTIC_CONFIG = "policy-semantic"
VECTOR_PROFILE = "policy-vector"
HNSW_CONFIG = "policy-hnsw"
SEMANTIC_K = 50  # Microsoft: "Whenever you use semantic ranking with vectors, set k to 50."


class SearchUnavailable(RuntimeError):
    """Azure AI Search or the embedding deployment is not configured."""


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> tuple[list[list[float]], int]:
        """One vector per text, and the tokens used."""
        ...


class IndexBackend(Protocol):
    def create_or_update_index(self, fields: list[dict[str, Any]]) -> None: ...

    def existing_hashes(self) -> dict[str, str]:
        """Document key -> content_hash of every document in the index."""
        ...

    def upload(self, documents: list[dict[str, Any]]) -> None: ...

    def delete(self, keys: list[str]) -> None: ...

    def search(self, **kwargs: Any) -> Iterable[dict[str, Any]]: ...


class BuildReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    chunks: int
    embedded: int
    uploaded: int
    deleted: int
    unchanged: int
    embed_calls: int
    embed_tokens: int


class Hit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str
    doc_id: str
    payer: str | None
    version: str | None
    effective_date: date
    section_path: tuple[str, ...]
    start: int
    end: int
    text: str
    score: float
    reranker_score: float | None


# Index fields, as plain data so tests can read them; `AzureSearchBackend` builds SDK objects.
FIELDS: list[dict[str, Any]] = [
    {"name": "id", "type": "Edm.String", "key": True},
    {"name": "chunk_id", "type": "Edm.String", "filterable": True},
    {"name": "doc_id", "type": "Edm.String", "filterable": True},
    {"name": "source", "type": "Edm.String", "filterable": True},
    {"name": "scenario", "type": "Edm.String", "filterable": True},
    {"name": "payer", "type": "Edm.String", "filterable": True},
    {"name": "policy_number", "type": "Edm.String", "filterable": True},
    {"name": "version", "type": "Edm.String", "filterable": True},
    {"name": "title", "type": "Edm.String"},
    {"name": "effective_date", "type": "Edm.DateTimeOffset", "filterable": True},
    {"name": "superseded_on", "type": "Edm.DateTimeOffset", "filterable": True},
    {"name": "section_path", "type": "Collection(Edm.String)"},
    {"name": "section_label", "type": "Edm.String", "searchable": True},
    {"name": "start", "type": "Edm.Int32"},
    {"name": "end", "type": "Edm.Int32"},
    {"name": "text", "type": "Edm.String"},
    {"name": "embed_text", "type": "Edm.String", "searchable": True},
    {
        "name": "embedding",
        "type": "Collection(Edm.Single)",
        "searchable": True,
        "retrievable": False,
        "dimensions": VECTOR_DIMENSIONS,
    },
    {"name": "content_hash", "type": "Edm.String", "filterable": True},
]
RETURNED = [
    "chunk_id",
    "doc_id",
    "payer",
    "version",
    "effective_date",
    "section_path",
    "start",
    "end",
    "text",
]


def doc_key(chunk_id: str) -> str:
    return base64.urlsafe_b64encode(chunk_id.encode("utf-8")).decode("ascii")


def chunk_id_of(key: str) -> str:
    return base64.urlsafe_b64decode(key.encode("ascii")).decode("utf-8")


def _odata_date(value: date) -> str:
    return f"{value.isoformat()}T00:00:00Z"


def _metadata(chunk: Chunk) -> dict[str, Any]:
    return {
        "id": doc_key(chunk.chunk_id),
        "chunk_id": chunk.chunk_id,
        "doc_id": chunk.doc_id,
        "source": chunk.source,
        "scenario": chunk.scenario,
        "payer": chunk.payer,
        "policy_number": chunk.policy_number,
        "version": chunk.version,
        "title": chunk.title,
        "effective_date": _odata_date(chunk.effective_date),
        "superseded_on": _odata_date(chunk.superseded_on) if chunk.superseded_on else None,
        "section_path": list(chunk.section_path),
        "section_label": PATH_SEPARATOR.join(chunk.section_path[1:]),
        "start": chunk.start,
        "end": chunk.end,
        "text": chunk.text,
        "embed_text": chunk.embed_text,
    }


def content_hash(chunk: Chunk) -> str:
    """SHA-256 over `embed_text` and the metadata stored with it."""
    payload = json.dumps(_metadata(chunk), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build(
    backend: IndexBackend,
    embedder: Embedder,
    chunks: Sequence[Chunk],
    *,
    max_embed_calls: int,
) -> BuildReport:
    """Bring the index in line with `chunks`; embed only what changed. Safe to run again."""
    backend.create_or_update_index(FIELDS)
    existing = backend.existing_hashes()
    wanted = {doc_key(c.chunk_id): (c, content_hash(c)) for c in chunks}
    changed = [(c, h) for key, (c, h) in wanted.items() if existing.get(key) != h]
    stale = sorted(set(existing) - set(wanted))
    batches = [changed[i : i + EMBED_BATCH] for i in range(0, len(changed), EMBED_BATCH)]
    if len(batches) > max_embed_calls:
        raise RuntimeError(
            f"{len(batches)} embedding calls needed, cap is {max_embed_calls}; nothing was changed"
        )
    tokens = 0
    for batch in batches:
        vectors, used = embedder.embed([c.embed_text for c, _ in batch])
        tokens += used
        backend.upload(
            [
                {**_metadata(c), "embedding": v, "content_hash": h}
                for (c, h), v in zip(batch, vectors, strict=True)
            ]
        )
    if stale:
        backend.delete(stale)
    return BuildReport(
        chunks=len(wanted),
        embedded=len(changed),
        uploaded=len(changed),
        deleted=len(stale),
        unchanged=len(wanted) - len(changed),
        embed_calls=len(batches),
        embed_tokens=tokens,
    )


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def in_force_filter(
    scenario: str, as_of: date, payer: str | None = None, doc_id: str | None = None
) -> str:
    """OData filter: the scenario's policies in force on `as_of`, of `payer` and `doc_id` if set."""
    day = _odata_date(as_of)
    parts = [
        f"scenario eq {_quote(scenario)}",
        f"effective_date le {day}",
        f"(superseded_on eq null or superseded_on gt {day})",
    ]
    if payer is not None:
        parts.append(f"payer eq {_quote(payer)}")
    if doc_id is not None:
        parts.append(f"doc_id eq {_quote(doc_id)}")
    return " and ".join(parts)


def search(
    backend: IndexBackend,
    embedder: Embedder,
    query: str,
    *,
    scenario: str,
    as_of: date,
    payer: str | None = None,
    doc_id: str | None = None,
    top: int = 5,
    semantic: bool = True,
) -> list[Hit]:
    """Hybrid (keyword + vector) search over policies in force on `as_of`, best first."""
    from azure.search.documents.models import VectorizedQuery

    (vector,), _ = embedder.embed([query])
    kwargs: dict[str, Any] = {
        "search_text": query,
        "search_fields": ["embed_text"],
        "filter": in_force_filter(scenario, as_of, payer, doc_id),
        "vector_queries": [
            VectorizedQuery(
                vector=vector,
                k_nearest_neighbors=SEMANTIC_K if semantic else top,
                fields="embedding",
            )
        ],
        "select": RETURNED,
        "top": top,
    }
    if semantic:
        kwargs["query_type"] = "semantic"
        kwargs["semantic_configuration_name"] = SEMANTIC_CONFIG
    hits: list[Hit] = []
    for row in backend.search(**kwargs):
        reranker = row.get("@search.reranker_score")
        hits.append(
            Hit(
                chunk_id=row["chunk_id"],
                doc_id=row["doc_id"],
                payer=row.get("payer"),
                version=row.get("version"),
                effective_date=date.fromisoformat(str(row["effective_date"])[:10]),
                section_path=tuple(row["section_path"]),
                start=row["start"],
                end=row["end"],
                text=row["text"],
                score=float(row["@search.score"]),
                reranker_score=float(reranker) if reranker is not None else None,
            )
        )
    return hits


class OpenAIEmbedder:
    """Embeddings from the Azure OpenAI v1 endpoint (`AZURE_OPENAI_EMBEDDING_DEPLOYMENT`)."""

    def __init__(self, settings: Settings) -> None:
        import openai

        if not settings.search_configured:
            raise SearchUnavailable("Azure AI Search or the embedding deployment is not set")
        assert settings.azure_openai_api_key is not None
        assert settings.azure_openai_embedding_deployment is not None
        self._deployment = settings.azure_openai_embedding_deployment
        self._client = openai.OpenAI(
            base_url=settings.azure_openai_base_url,
            api_key=settings.azure_openai_api_key.get_secret_value(),
            timeout=settings.llm_timeout_s,
            max_retries=settings.llm_transport_retries,
        )

    def embed(self, texts: Sequence[str]) -> tuple[list[list[float]], int]:
        reply = self._client.embeddings.create(model=self._deployment, input=list(texts))
        ordered = sorted(reply.data, key=lambda d: d.index)
        return [d.embedding for d in ordered], reply.usage.prompt_tokens


class AzureSearchBackend:
    """`IndexBackend` on Azure AI Search, with the `azure-search-documents` SDK."""

    def __init__(self, settings: Settings) -> None:
        from azure.core.credentials import AzureKeyCredential
        from azure.search.documents import SearchClient
        from azure.search.documents.indexes import SearchIndexClient

        if not settings.search_configured:
            raise SearchUnavailable("Azure AI Search or the embedding deployment is not set")
        assert settings.azure_search_endpoint is not None
        assert settings.azure_search_api_key is not None
        credential = AzureKeyCredential(settings.azure_search_api_key.get_secret_value())
        self._name = settings.azure_search_index
        self._indexes = SearchIndexClient(settings.azure_search_endpoint, credential)
        self._client = SearchClient(settings.azure_search_endpoint, self._name, credential)

    def create_or_update_index(self, fields: list[dict[str, Any]]) -> None:
        from azure.search.documents.indexes.models import (
            HnswAlgorithmConfiguration,
            SearchField,
            SearchIndex,
            SemanticConfiguration,
            SemanticField,
            SemanticPrioritizedFields,
            SemanticSearch,
            VectorSearch,
            VectorSearchProfile,
        )

        sdk_fields = []
        for f in fields:
            vector = "dimensions" in f
            sdk_fields.append(
                SearchField(
                    name=f["name"],
                    type=f["type"],
                    key=f.get("key", False),
                    searchable=f.get("searchable", False),
                    filterable=f.get("filterable", False),
                    retrievable=f.get("retrievable", True),
                    vector_search_dimensions=f.get("dimensions"),
                    vector_search_profile_name=VECTOR_PROFILE if vector else None,
                )
            )
        index = SearchIndex(
            name=self._name,
            fields=sdk_fields,
            vector_search=VectorSearch(
                algorithms=[HnswAlgorithmConfiguration(name=HNSW_CONFIG)],
                profiles=[
                    VectorSearchProfile(
                        name=VECTOR_PROFILE, algorithm_configuration_name=HNSW_CONFIG
                    )
                ],
            ),
            semantic_search=SemanticSearch(
                default_configuration_name=SEMANTIC_CONFIG,
                configurations=[
                    SemanticConfiguration(
                        name=SEMANTIC_CONFIG,
                        prioritized_fields=SemanticPrioritizedFields(
                            title_field=SemanticField(field_name="section_label"),
                            content_fields=[SemanticField(field_name="embed_text")],
                        ),
                    )
                ],
            ),
        )
        self._indexes.create_or_update_index(index)

    def existing_hashes(self) -> dict[str, str]:
        rows = self._client.search(search_text="*", select=["id", "content_hash"], top=1000)
        return {str(r["id"]): str(r["content_hash"]) for r in rows}

    def upload(self, documents: list[dict[str, Any]]) -> None:
        results = self._client.merge_or_upload_documents(documents=documents)
        failed = [r.key for r in results if not r.succeeded]
        if failed:
            raise RuntimeError(f"upload failed for {len(failed)} documents")

    def delete(self, keys: list[str]) -> None:
        self._client.delete_documents(documents=[{"id": k} for k in keys])

    def search(self, **kwargs: Any) -> Iterable[dict[str, Any]]:
        return self._client.search(**kwargs)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build or query the policy search index.")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="create or update the index; embed only changed chunks")
    b.add_argument("--max-embed-calls", type=int, default=5)
    s = sub.add_parser("search", help="hybrid search over policies in force on a date")
    s.add_argument("query")
    s.add_argument("--scenario", required=True, choices=["lumbar_esi", "knee_mri"])
    s.add_argument("--payer")
    s.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    s.add_argument("--top", type=int, default=5)
    args = parser.parse_args(argv)

    settings = get_settings()
    backend = AzureSearchBackend(settings)
    embedder = OpenAIEmbedder(settings)
    if args.command == "build":
        report = build(backend, embedder, chunk_corpus(), max_embed_calls=args.max_embed_calls)
        price = settings.price_embedding_per_mtok
        cost = report.embed_tokens * price / 1e6 if price is not None else None
        print(report.model_dump_json())
        print(f"embedding cost USD: {cost:.6f}" if cost is not None else "embedding cost: null")
        return
    hits = search(
        backend,
        embedder,
        args.query,
        scenario=args.scenario,
        as_of=args.as_of,
        payer=args.payer,
        top=args.top,
        semantic=settings.azure_search_semantic,
    )
    for h in hits:
        rerank = f"{h.reranker_score:.2f}" if h.reranker_score is not None else "-"
        version = f"v{h.version}" if h.version else "no version"
        print(f"{h.score:.4f} {rerank:>5}  {h.chunk_id}  ({version}, {h.effective_date})")
        print(f"    {h.text[:110]}")


if __name__ == "__main__":
    main()
