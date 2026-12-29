"""Criteria extraction against the real index and model. Skipped unless both are configured.

Run with `uv run pytest -m integration` after `uv run python -m app.policy_rag.index build`, with
AZURE_OPENAI_DEPLOYMENT set (for example gpt-4.1-mini). One model call on a dev policy, about
$0.002.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.config import Settings
from app.llm import make_model
from app.policy_rag.chunking import chunk_corpus
from app.policy_rag.corpus import contains_quote
from app.policy_rag.criteria import CRITERION_NAMES, extract_criteria
from app.policy_rag.index import AzureSearchBackend, OpenAIEmbedder

SETTINGS = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not (SETTINGS.search_configured and SETTINGS.model_configured),
        reason="Azure AI Search or the Azure OpenAI chat deployment is not configured",
    ),
]


def test_criteria_come_with_verbatim_citations_from_the_policy_in_force() -> None:
    texts = {c.chunk_id: c.text for c in chunk_corpus()}
    result = extract_criteria(
        "Demo Payer B",
        "knee_mri",
        "knee pain",
        date(2026, 12, 29),
        model=make_model(SETTINGS),
        backend=AzureSearchBackend(SETTINGS),
        embedder=OpenAIEmbedder(SETTINGS),
        settings=SETTINGS,
    )
    assert result.status == "ok"
    assert result.policy.doc_id == "demo-payer-b_knee-mri_v1"
    assert result.criteria
    for c in result.criteria:
        assert c.name in CRITERION_NAMES["knee_mri"]
        assert c.citation.doc_id == "demo-payer-b_knee-mri_v1"
        assert contains_quote(texts[c.citation.chunk_id], c.citation.quote)
