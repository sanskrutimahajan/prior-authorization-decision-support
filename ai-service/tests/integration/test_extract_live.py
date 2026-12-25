"""The four seed cases against the model LLM_PROVIDER names. Skipped when it is not configured.

Run with `uv run pytest -m integration`:
- Azure (default): set AZURE_OPENAI_BASE_URL, AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT.
  Costs a few cents per run.
- local: LLM_PROVIDER=local LOCAL_LLM_MODEL=qwen2.5:7b-instruct with Ollama running. No token
  cost; set LLM_TIMEOUT_S=300 on a laptop.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.extraction.service import extract_evidence
from app.llm import make_model

EVAL = Path(__file__).parents[3] / "ai-builder" / "evaluation"
SETTINGS = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not SETTINGS.model_configured, reason=f"the {SETTINGS.llm_provider} model is not configured"
    ),
]


@pytest.mark.parametrize(
    "source", ["complete.txt", "conflict.txt", "missing-negated.txt", "unsupported-scope.txt"]
)
def test_seed_case_returns_validated_json(source: str) -> None:
    text = (EVAL / source).read_text(encoding="utf-8")
    out = extract_evidence(text, make_model(SETTINGS), SETTINGS)
    assert out.status == "ok", out.errors
    assert out.evidence is not None
