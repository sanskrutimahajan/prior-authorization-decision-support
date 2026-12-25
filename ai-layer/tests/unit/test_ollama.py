"""Ollama adapter against a mocked HTTP transport, plus one live test (marked integration)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from priorauth.config import load_settings
from priorauth.llm.base import post_with_retries
from priorauth.llm.ollama import OllamaError, OllamaProvider

SETTINGS = load_settings().llm.model_copy(update={"retry_backoff_s": 0.0})  # no waits


def _client(handler: Any) -> httpx.Client:
    return httpx.Client(base_url="http://ollama.test", transport=httpx.MockTransport(handler))


def test_digest_options_and_request_body() -> None:
    seen: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200, json={"models": [{"name": SETTINGS.model, "digest": "abc123"}]}
            )
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": '{"x": 1}'}})

    p = OllamaProvider(SETTINGS, _client(handler))
    assert p.model_name == SETTINGS.model and p.model_digest() == "abc123"
    assert p.complete_json("hi", schema={"type": "object"}) == '{"x": 1}'
    body = seen[0]
    assert body["format"] == {"type": "object"} and body["stream"] is False
    assert body["options"] == {
        "temperature": SETTINGS.temperature,
        "seed": SETTINGS.seed,
        "num_ctx": SETTINGS.ollama.num_ctx,
    }


def test_missing_model_and_retries() -> None:
    p = OllamaProvider(SETTINGS, _client(lambda r: httpx.Response(200, json={"models": []})))
    with pytest.raises(OllamaError, match="not pulled"):
        p.model_digest()
    calls = {"n": 0}

    def flaky(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("down")
        return httpx.Response(200, json={"message": {"content": "{}"}})

    assert OllamaProvider(SETTINGS, _client(flaky)).complete_json("x", schema={}) == "{}"
    always_down = OllamaProvider(SETTINGS, _client(lambda r: httpx.Response(500)))
    with pytest.raises(OllamaError, match="failed after"):
        always_down.complete_json("x", schema={})


def test_client_errors_are_not_retried_and_digest_errors_are_llm_errors() -> None:
    calls = {"n": 0}

    def not_found(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(404, json={"error": "model not found"})

    p = OllamaProvider(SETTINGS, _client(not_found))
    with pytest.raises(OllamaError, match="HTTP 404"):
        p.complete_json("x", schema={})
    assert calls["n"] == 1
    with pytest.raises(OllamaError, match="cannot read the model list"):
        p.model_digest()

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(OllamaError, match="cannot read the model list"):
        OllamaProvider(SETTINGS, _client(down)).model_digest()


def test_retry_waits_grow_exponentially() -> None:
    waits: list[float] = []
    client = _client(lambda r: httpx.Response(503))
    with pytest.raises(OllamaError, match="failed after 4 attempts"):
        post_with_retries(
            client,
            "/api/chat",
            {},
            attempts=4,
            backoff_s=0.5,
            error=OllamaError,
            sleep=waits.append,
        )
    assert waits == [0.5, 1.0, 2.0]


@pytest.mark.integration
def test_live_ollama_returns_schema_json() -> None:
    p = OllamaProvider(SETTINGS)
    out = p.complete_json(
        'Return the value from: "Score: 42 points".',
        schema={
            "type": "object",
            "properties": {"score": {"type": "number"}},
            "required": ["score"],
        },
    )
    assert json.loads(out)["score"] == 42


def test_overlong_prompt_is_refused_not_truncated() -> None:
    small = SETTINGS.model_copy(update={"max_prompt_chars": 50})
    p = OllamaProvider(
        small, _client(lambda r: httpx.Response(200, json={"message": {"content": "{}"}}))
    )
    with pytest.raises(OllamaError, match="would be truncated"):
        p.complete_json("x" * 60, schema={})
