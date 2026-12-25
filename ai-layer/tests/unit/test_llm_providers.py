"""Provider factory, local-only guard and the OpenAI-style adapter (mocked HTTP)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from priorauth.config import load_settings
from priorauth.llm.base import LLMError
from priorauth.llm.factory import (
    NonLocalModelServerError,
    check_local,
    make_provider,
    provider_options,
)
from priorauth.llm.ollama import OllamaProvider
from priorauth.llm.openai_compatible import OpenAICompatibleProvider

BASE = load_settings().llm.model_copy(update={"retry_backoff_s": 0.0})  # no waits in tests


def _settings(**over: Any):  # type: ignore[no-untyped-def]
    oa = {**BASE.openai_compatible.model_dump(), **over.pop("openai_compatible", {})}
    return BASE.model_copy(
        update={**over, "openai_compatible": BASE.openai_compatible.model_copy(update=oa)}
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:11434",
        "http://127.0.0.1:8000/v1",
        "http://10.1.2.3:8080",
        "http://192.168.1.5",
        "http://[::1]:11434",
        "http://ollama:11434",
    ],
)
def test_local_addresses_are_accepted(url: str) -> None:
    check_local(url, allowed_hosts=["ollama"])


@pytest.mark.parametrize(
    "url",
    [
        "https://api.example.com/v1",
        "http://8.8.8.8:11434",
        "http://0.0.0.0:11434",
        "http://",
        "http://ollama:11434",
    ],
)
def test_remote_or_unlisted_addresses_are_refused(url: str) -> None:
    with pytest.raises(NonLocalModelServerError):
        check_local(url, allowed_hosts=[])


def test_factory_picks_the_adapter_and_applies_the_guard() -> None:
    assert isinstance(make_provider(BASE), OllamaProvider)
    oa = _settings(
        provider="openai_compatible",
        base_url="http://127.0.0.1:8000/v1",
        openai_compatible={"model_version": "sha256:abc"},
    )
    p = make_provider(oa)
    assert isinstance(p, OpenAICompatibleProvider) and p.model_digest() == "sha256:abc"
    assert provider_options(p) == {
        "temperature": BASE.temperature,
        "seed": BASE.seed,
        "structured_output": "json_schema",
    }
    with pytest.raises(NonLocalModelServerError):
        make_provider(_settings(base_url="https://api.example.com"))


def test_openai_adapter_requires_a_model_version_and_key_if_named(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError, match="model_version"):
        OpenAICompatibleProvider(_settings(provider="openai_compatible"))
    s = _settings(
        provider="openai_compatible",
        openai_compatible={"model_version": "m1", "api_key_env": "LOCAL_LLM_KEY"},
    )
    monkeypatch.delenv("LOCAL_LLM_KEY", raising=False)
    with pytest.raises(ValueError, match="LOCAL_LLM_KEY"):
        OpenAICompatibleProvider(s)
    monkeypatch.setenv("LOCAL_LLM_KEY", "k")
    OpenAICompatibleProvider(s)


def _client(seen: list[dict[str, Any]], reply: Any = None, status: int = 200) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append({"path": request.url.path, "body": json.loads(request.content)})
        body = reply if reply is not None else {"choices": [{"message": {"content": '{"x": 1}'}}]}
        return httpx.Response(status, json=body)

    return httpx.Client(base_url="http://127.0.0.1:8000/v1", transport=httpx.MockTransport(handler))


@pytest.mark.parametrize("mode", ["json_schema", "json_object", "prompt_only"])
def test_openai_adapter_request_by_mode(mode: str) -> None:
    seen: list[dict[str, Any]] = []
    s = _settings(
        provider="openai_compatible",
        openai_compatible={"model_version": "m1", "structured_output": mode},
    )
    p = OpenAICompatibleProvider(s, _client(seen))
    schema = {"type": "object", "properties": {"x": {"type": "number"}}}
    assert p.complete_json("hi", schema=schema) == '{"x": 1}'
    body = seen[0]["body"]
    assert seen[0]["path"].endswith("/chat/completions")
    assert body["temperature"] == BASE.temperature and body["seed"] == BASE.seed
    if mode == "json_schema":
        assert body["response_format"]["json_schema"]["schema"] == schema
    elif mode == "json_object":
        assert body["response_format"] == {"type": "json_object"}
    else:
        assert (
            "response_format" not in body and json.dumps(schema) in body["messages"][0]["content"]
        )


def test_openai_adapter_failures_raise_llm_error() -> None:
    s = _settings(provider="openai_compatible", openai_compatible={"model_version": "m1"})
    seen: list[dict[str, Any]] = []
    with pytest.raises(LLMError, match="no message content"):
        OpenAICompatibleProvider(s, _client(seen, reply={"no": "choices"})).complete_json(
            "x", schema={}
        )
    assert len(seen) == 1  # a malformed answer is not retried
    seen.clear()
    with pytest.raises(LLMError, match="failed after 3 attempts"):
        OpenAICompatibleProvider(s, _client(seen, status=500)).complete_json("x", schema={})
    assert len(seen) == 3  # 5xx is retried
    seen.clear()
    with pytest.raises(LLMError, match="refused the request: HTTP 404"):
        OpenAICompatibleProvider(s, _client(seen, status=404)).complete_json("x", schema={})
    assert len(seen) == 1  # 4xx fails at once
    small = _settings(
        provider="openai_compatible", max_prompt_chars=10, openai_compatible={"model_version": "m1"}
    )
    with pytest.raises(LLMError, match="truncated"):
        OpenAICompatibleProvider(small, _client([])).complete_json("x" * 20, schema={})


@pytest.mark.integration
def test_live_openai_style_endpoint_on_local_ollama() -> None:
    s = _settings(
        provider="openai_compatible",
        base_url="http://localhost:11434/v1",
        openai_compatible={"model_version": "qwen2.5:7b-instruct@845dbda0ea48"},
    )
    out = make_provider(s).complete_json(
        'Return the value from: "Score: 42 points".',
        schema={
            "type": "object",
            "properties": {"score": {"type": "number"}},
            "required": ["score"],
        },
    )
    assert json.loads(out)["score"] == 42
