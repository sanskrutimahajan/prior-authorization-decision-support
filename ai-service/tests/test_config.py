"""Settings load from the environment and from a copy of .env.example."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.config import Settings

EXAMPLE = Path(__file__).parents[1] / ".env.example"


def test_a_fresh_copy_of_env_example_loads_as_not_configured() -> None:
    s = Settings(_env_file=EXAMPLE)
    assert not s.model_configured
    assert (s.price_input_per_mtok, s.price_output_per_mtok) == (None, None)


def test_env_example_lists_every_setting() -> None:
    named = set(re.findall(r"^#? ?([A-Z_]+)=", EXAMPLE.read_text(encoding="utf-8"), re.M))
    fields = {f.upper() for f in Settings.model_fields} - {"PROMPTS_DIR"}
    assert named == fields


def test_environment_configures_the_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AZURE_OPENAI_BASE_URL", "https://r.openai.azure.com/openai/v1/")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "sk-test-secret-123")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "d")
    monkeypatch.setenv("PRICE_INPUT_PER_MTOK", "0.4")
    s = Settings(_env_file=None)
    assert s.model_configured and s.price_input_per_mtok == 0.4
    assert "sk-test-secret-123" not in repr(s)  # the key is a secret and never printed
