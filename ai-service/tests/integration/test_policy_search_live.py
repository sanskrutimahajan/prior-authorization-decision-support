"""Hybrid search against the real policy index. Skipped when Azure AI Search is not configured.

Run with `uv run pytest -m integration` after `uv run python -m app.policy_rag.index build`.
Embeds one short query (a fraction of a cent).
"""

from __future__ import annotations

from datetime import date

import pytest

from app.config import Settings
from app.policy_rag.chunking import chunk_corpus
from app.policy_rag.index import AzureSearchBackend, OpenAIEmbedder, search

SETTINGS = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SETTINGS.search_configured, reason="Azure AI Search is not configured"),
]


def test_search_returns_in_force_chunks_with_exact_text() -> None:
    texts = {c.chunk_id: c.text for c in chunk_corpus()}
    hits = search(
        AzureSearchBackend(SETTINGS),
        OpenAIEmbedder(SETTINGS),
        "weeks of physical therapy",
        scenario="lumbar_esi",
        payer="Demo Payer D",
        as_of=date(2026, 6, 30),
        semantic=SETTINGS.azure_search_semantic,
    )
    assert hits
    assert {h.version for h in hits} == {"1.0"}
    assert all(h.text == texts[h.chunk_id] for h in hits)
