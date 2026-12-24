"""The four seed cases against a real Azure OpenAI deployment. Costs a few cents per run.

Run with `uv run pytest -m integration` after setting AZURE_OPENAI_BASE_URL, AZURE_OPENAI_API_KEY
and AZURE_OPENAI_DEPLOYMENT (environment or ai-service/.env). Skipped when they are not set.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.extraction.service import extract_evidence
from app.llm import AzureOpenAIChat

EVAL = Path(__file__).parents[3] / "ai" / "evaluation"
SETTINGS = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SETTINGS.model_configured, reason="Azure OpenAI is not configured"),
]


@pytest.mark.parametrize(
    "source", ["complete.txt", "conflict.txt", "missing-negated.txt", "unsupported-scope.txt"]
)
def test_seed_case_returns_validated_json(source: str) -> None:
    text = (EVAL / source).read_text(encoding="utf-8")
    out = extract_evidence(text, AzureOpenAIChat(SETTINGS), SETTINGS)
    assert out.status == "ok", out.errors
    assert out.evidence is not None
