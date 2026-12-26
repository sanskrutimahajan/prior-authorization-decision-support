"""Prompt file, strict schema, the retry rule and the /extract endpoint, with a scripted model."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.extraction.prompts import load_prompt, render_extraction
from app.extraction.service import extract_evidence
from app.extraction.strict_schema import UNSUPPORTED, strict_schema
from app.llm import LLMUnavailable, make_model
from app.main import app, get_model
from app.schemas.evidence import EVIDENCE_FIELDS, EvidenceExtraction
from tests.fakes import FakeModel, reply
from tests.recorded import recorded_json

ROOT = Path(__file__).parents[2]
EVAL = ROOT / "ai-builder" / "evaluation"


def _text(name: str) -> str:
    return (EVAL / name).read_text(encoding="utf-8")


UNSUPPORTED_SCOPE_REPLY = json.dumps(
    {
        "scopeMatch": {"value": False, "quote": "Diagnosis: Breast Cancer."},
        "diagnosis": {"value": "Breast Cancer", "quote": "Diagnosis: Breast Cancer."},
        "treatment": {"value": "Chemo Therapy", "quote": "Requested treatment: Chemo Therapy."},
        **{
            k: {"value": None, "quote": ""}
            for k in EVIDENCE_FIELDS
            if k not in ("scopeMatch", "diagnosis", "treatment")
        },
        "warnings": [
            {
                "code": "UNSUPPORTED_SCOPE",
                "field": "scopeMatch",
                "message": "Diagnosis and treatment are outside the supported scope.",
            }
        ],
    }
)

# The four seed cases of ai-builder/evaluation, with the answers the model gave (the
# unsupported-scope case was only recorded as an app screenshot, so its answer is written out
# above).
SEEDS = [
    ("complete.txt", recorded_json("complete.actual.json")),
    ("conflict.txt", recorded_json("conflict.actual.json")),
    ("missing-negated.txt", recorded_json("missing-negated.revised.actual.json")),
    ("unsupported-scope.txt", UNSUPPORTED_SCOPE_REPLY),
]


def _settings(**kw: Any) -> Settings:
    return Settings(_env_file=None, **kw)


# --- prompt and schema ---------------------------------------------------------------------


def test_extract_v1_is_the_ai_builder_prompt_unchanged() -> None:
    ours = (Path(__file__).parents[1] / "prompts" / "extract_v1.txt").read_bytes()
    assert ours == (ROOT / "ai-builder" / "prompt.txt").read_bytes()


def test_rendering_puts_the_document_where_ai_builder_did() -> None:
    prompt = load_prompt(_settings().prompts_dir, "extract_v1")
    rendered = render_extraction(prompt, "NOTE TEXT")
    assert rendered.count("NOTE TEXT") == 1 and "DocumentText" not in rendered
    assert rendered.index("DOCUMENT:") < rendered.index("NOTE TEXT")
    broken = prompt.model_copy(update={"text": "no placeholder"})
    with pytest.raises(ValueError, match="exactly once"):
        render_extraction(broken, "x")


def _walk(node: Any, depth: int = 0) -> Iterator[tuple[dict[str, Any], int]]:
    if isinstance(node, dict):
        yield node, depth
        for v in node.values():
            yield from _walk(v, depth + 1)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, depth)


def test_strict_schema_uses_only_supported_keywords() -> None:
    schema = strict_schema(EvidenceExtraction)
    nodes = list(_walk(schema))
    assert not any(UNSUPPORTED & node.keys() for node, _ in nodes)
    objects = [n for n, _ in nodes if n.get("type") == "object"]
    assert all(o["additionalProperties"] is False for o in objects)
    assert all(sorted(o["required"]) == sorted(o["properties"]) for o in objects)
    assert sum(len(o["properties"]) for o in objects) <= 100  # documented strict-mode limits
    # the full model still enforces what was stripped
    assert "minimum" in json.dumps(EvidenceExtraction.model_json_schema())


# --- the retry rule ------------------------------------------------------------------------


@pytest.mark.parametrize(("source", "answer"), SEEDS, ids=[s for s, _ in SEEDS])
def test_all_four_seed_cases_return_validated_evidence(source: str, answer: str) -> None:
    model = FakeModel([reply(answer)])
    out = extract_evidence(_text(source), model, _settings())
    assert out.status == "ok" and out.evidence is not None and out.run.attempts == 1
    assert out.errors == []
    assert model.calls[0][0]["content"].endswith(_text(source) + "\n \n")


def test_conflict_case_comes_back_fixed_without_a_retry() -> None:
    out = extract_evidence(
        _text("conflict.txt"),
        FakeModel([reply(recorded_json("conflict.actual.json"))]),
        _settings(),
    )
    assert out.run.attempts == 1 and out.evidence is not None
    assert out.evidence.scopeMatch.value is True  # bug 1 fixed
    assert out.evidence.physicalTherapyWeeks.quote == ""  # bug 2 fixed
    assert [i.code for i in out.issues] == [
        "scope_match_malformed",
        "quote_without_value",
        "quote_without_value",
    ]


@pytest.mark.parametrize(
    "bad",
    [
        reply("not json"),
        reply(None),
        reply(None, refusal="I can't help with that."),
        reply(json.dumps({"diagnosis": "missing everything else"})),
    ],
    ids=["not-json", "empty", "refusal", "wrong-shape"],
)
def test_one_retry_with_the_error_then_success(bad: Any) -> None:
    model = FakeModel([bad, reply(recorded_json("complete.actual.json"))])
    out = extract_evidence(_text("complete.txt"), model, _settings())
    assert out.status == "ok" and out.run.attempts == 2 and len(out.errors) == 1
    retry_msg = model.calls[1][-1]["content"]
    assert retry_msg.startswith("Your previous answer could not be used: ")
    assert out.errors[0] in retry_msg
    assert [m["role"] for m in model.calls[1]] == ["user", "assistant", "user"]
    assert (out.run.prompt_tokens, out.run.completion_tokens) == (200, 40)


def test_two_failures_give_needs_manual_entry_and_no_evidence() -> None:
    model = FakeModel([reply("not json"), reply('{"scopeMatch": 1}')])
    out = extract_evidence(_text("complete.txt"), model, _settings())
    assert out.status == "needs_manual_entry" and out.evidence is None
    assert out.run.attempts == 2 and len(out.errors) == 2 and out.issues == []


def test_cost_is_computed_only_from_configured_prices() -> None:
    answer = reply(recorded_json("complete.actual.json"))
    assert extract_evidence("x", FakeModel([answer]), _settings()).run.cost_usd is None
    priced = _settings(price_input_per_mtok=0.4, price_output_per_mtok=1.6)
    out = extract_evidence(_text("complete.txt"), FakeModel([answer]), priced)
    assert out.run.cost_usd == pytest.approx((100 * 0.4 + 20 * 1.6) / 1_000_000)


def test_run_is_logged_without_document_text(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="app.extraction.service"):
        extract_evidence(
            _text("conflict.txt"),
            FakeModel([reply(recorded_json("conflict.actual.json"))]),
            _settings(),
        )
    (line,) = [r.getMessage() for r in caplog.records if r.name == "app.extraction.service"]
    assert "prompt=extract_v3" in line and "deployment=fake-deployment" in line
    assert "tokens=100+20" in line and "issues=scope_match_malformed" in line
    assert "Radiculopathy" not in caplog.text and "physical therapy" not in caplog.text


# --- endpoint ------------------------------------------------------------------------------


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def _use(model: FakeModel, **settings: Any) -> None:
    app.dependency_overrides[get_model] = lambda: model
    app.dependency_overrides[get_settings] = lambda: _settings(**settings)


def test_extract_endpoint_returns_validated_evidence(client: TestClient) -> None:
    _use(FakeModel([reply(recorded_json("conflict.actual.json"))]))
    res = client.post("/extract", json={"document_text": _text("conflict.txt")})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok" and body["evidence"]["scopeMatch"]["value"] is True
    assert body["run"]["prompt_version"] == "extract_v3"
    EvidenceExtraction.model_validate(body["evidence"])


def test_extract_endpoint_errors(client: TestClient) -> None:
    app.dependency_overrides[get_settings] = lambda: _settings()  # nothing configured
    assert client.post("/extract", json={"document_text": "x"}).status_code == 503
    _use(FakeModel([]), max_document_chars=10)
    assert client.post("/extract", json={"document_text": "x" * 11}).status_code == 413
    assert client.post("/extract", json={"document_text": ""}).status_code == 422
    _use(FakeModel([LLMUnavailable("model call failed: APIConnectionError")]))
    res = client.post("/extract", json={"document_text": "x"})
    assert res.status_code == 502 and "APIConnectionError" in res.json()["detail"]


# --- the Azure OpenAI client, against a mock HTTP server -----------------------------------

AZURE = {
    "azure_openai_base_url": "https://example-resource.openai.azure.com/openai/v1/",
    "azure_openai_api_key": "test-key",
    "azure_openai_deployment": "gpt-test-deployment",
    "llm_transport_retries": 0,
}


def test_azure_client_sends_strict_structured_output_request() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200,
            json={
                "id": "c1",
                "object": "chat.completion",
                "created": 0,
                "model": "gpt-test-2026-01-01",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "{}", "refusal": None},
                    }
                ],
                "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
            },
        )

    chat = make_model(
        _settings(**AZURE), http_client=httpx2.Client(transport=httpx2.MockTransport(handler))
    )
    out = chat.complete_json([{"role": "user", "content": "hi"}], {"type": "object"}, "S")
    (request,) = seen
    assert str(request.url) == (
        "https://example-resource.openai.azure.com/openai/v1/chat/completions"
    )
    assert request.headers["authorization"] == "Bearer test-key"
    body = json.loads(request.content)
    assert body["model"] == "gpt-test-deployment"
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "S", "strict": True, "schema": {"type": "object"}},
    }
    assert (body["temperature"], body["seed"]) == (0.0, 42)
    assert (out.content, out.model, out.prompt_tokens, out.completion_tokens) == (
        "{}",
        "gpt-test-2026-01-01",
        11,
        3,
    )


def test_azure_client_failures_become_llm_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": {"message": "boom"}})

    chat = make_model(
        _settings(**AZURE), http_client=httpx2.Client(transport=httpx2.MockTransport(handler))
    )
    with pytest.raises(LLMUnavailable, match="InternalServerError"):
        chat.complete_json([{"role": "user", "content": "hi"}], {"type": "object"}, "S")
    with pytest.raises(LLMUnavailable, match="not configured"):
        make_model(_settings())
    with pytest.raises(LLMUnavailable, match="local model is not configured"):
        make_model(_settings(llm_provider="local"))


def _completion(model: str) -> dict[str, object]:
    return {
        "id": "c1",
        "object": "chat.completion",
        "created": 0,
        "model": model,
        "choices": [
            {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "{}"}}
        ],
        "usage": {"prompt_tokens": 7, "completion_tokens": 2, "total_tokens": 9},
    }


def test_local_provider_calls_the_local_server_even_with_azure_set() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=_completion("qwen2.5:7b-instruct"))

    settings = _settings(**AZURE, llm_provider="local", local_llm_model="qwen2.5:7b-instruct")
    chat = make_model(settings, http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    assert chat.deployment == "qwen2.5:7b-instruct"
    out = chat.complete_json([{"role": "user", "content": "hi"}], {"type": "object"}, "S")
    (request,) = seen
    assert str(request.url) == "http://localhost:11434/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer ollama"  # never the Azure key
    body = json.loads(request.content)
    assert body["model"] == "qwen2.5:7b-instruct"
    assert body["response_format"]["json_schema"]["strict"] is True
    assert (out.refusal, out.prompt_tokens) == (None, 7)


def test_local_runs_record_the_provider_and_no_cost() -> None:
    settings = _settings(
        llm_provider="local",
        local_llm_model="qwen2.5:7b-instruct",
        price_input_per_mtok=0.4,
        price_output_per_mtok=1.6,
    )
    answer = reply(recorded_json("complete.actual.json"))
    out = extract_evidence(_text("complete.txt"), FakeModel([answer]), settings)
    assert out.status == "ok"
    assert (out.run.provider, out.run.cost_usd) == ("local", None)


def test_extract_v3_is_the_default_prompt() -> None:
    assert Settings.model_fields["extract_prompt_version"].default == "extract_v3"


@pytest.mark.parametrize("version", ["extract_v2", "extract_v3"])
def test_extract_prompts_keep_the_v2_rules(version: str) -> None:
    text = load_prompt(_settings().prompts_dir, version).text.lower()
    assert "copied forward" in text and "never a conflict" in text
    assert "six weeks" in text and "tfesi" in text


@pytest.mark.parametrize("version", ["extract_v2", "extract_v3"])
def test_extract_prompt_names_every_warning_code_and_renders(version: str) -> None:
    from typing import get_args

    from app.schemas.evidence import WarningCode

    prompt = load_prompt(_settings().prompts_dir, version)
    assert all(code in prompt.text for code in get_args(WarningCode))
    assert "conservative care is providing adequate relief" in prompt.text.lower()
    rendered = render_extraction(prompt, "NOTE TEXT")
    assert rendered.count("NOTE TEXT") == 1 and rendered.endswith("NOTE TEXT\n \n")
