"""Model access behind a small interface, so tests and evals can swap the model.

`OpenAIChat` uses the OpenAI client with structured output (`response_format` type
`json_schema`, `strict`) against either endpoint:
- Azure OpenAI v1, as Microsoft documents it:
  https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs
- a local OpenAI-compatible server (Ollama: https://docs.ollama.com/api/openai-compatibility).
  Ollama needs an API key in the request but ignores it. Its page does not name `json_schema`;
  a run against qwen2.5:7b-instruct returned JSON with exactly the schema's keys and token usage.
`make_model(settings)` builds the one LLM_PROVIDER names. The SDK retries connection errors,
429 and 5xx (`llm_transport_retries`); a failure after that raises `LLMUnavailable`.
"""

from __future__ import annotations

import time
from typing import Any, Protocol, cast

import httpx2
import openai
from openai.types.chat import ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONSchema
from pydantic import BaseModel

from app.config import Settings


class LLMUnavailable(RuntimeError):
    """The model could not be reached or refused the request (not a content problem)."""


class LLMReply(BaseModel):
    content: str | None
    refusal: str | None
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float


class ChatModel(Protocol):
    @property
    def deployment(self) -> str: ...

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply: ...


LOCAL_API_KEY = "ollama"  # required by the client, ignored by the local server


class OpenAIChat:
    def __init__(
        self,
        settings: Settings,
        *,
        base_url: str,
        api_key: str,
        deployment: str,
        http_client: httpx2.Client | None = None,
    ) -> None:
        self._settings = settings
        self._deployment = deployment
        self._client = openai.OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=settings.llm_timeout_s,
            max_retries=settings.llm_transport_retries,
            http_client=http_client,  # tests pass a mock transport
        )

    @property
    def deployment(self) -> str:
        return self._deployment

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        response_format: ResponseFormatJSONSchema = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        }
        start = time.perf_counter()
        try:
            completion = self._client.chat.completions.create(
                model=self._deployment,
                messages=cast(list[ChatCompletionMessageParam], messages),
                response_format=response_format,
                temperature=self._settings.llm_temperature,
                seed=self._settings.llm_seed,
            )
        except openai.APIError as e:
            raise LLMUnavailable(f"model call failed: {type(e).__name__}") from e
        latency_ms = (time.perf_counter() - start) * 1000
        message = completion.choices[0].message
        usage = completion.usage
        return LLMReply(
            content=message.content,
            refusal=message.refusal,
            model=completion.model,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            latency_ms=round(latency_ms, 1),
        )


def make_model(settings: Settings, http_client: httpx2.Client | None = None) -> OpenAIChat:
    """The model LLM_PROVIDER names; `LLMUnavailable` if that provider is not configured."""
    if not settings.model_configured:
        raise LLMUnavailable(f"the {settings.llm_provider} model is not configured")
    if settings.llm_provider == "local":
        assert settings.local_llm_model
        return OpenAIChat(
            settings,
            base_url=settings.local_llm_base_url,
            api_key=LOCAL_API_KEY,
            deployment=settings.local_llm_model,
            http_client=http_client,
        )
    assert settings.azure_openai_base_url and settings.azure_openai_deployment
    assert settings.azure_openai_api_key is not None
    return OpenAIChat(
        settings,
        base_url=settings.azure_openai_base_url,
        api_key=settings.azure_openai_api_key.get_secret_value(),
        deployment=settings.azure_openai_deployment,
        http_client=http_client,
    )
