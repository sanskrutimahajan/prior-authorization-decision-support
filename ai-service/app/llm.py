"""Model access behind a small interface, so tests and evals can swap the model.

`AzureOpenAIChat` uses the OpenAI client against the Azure OpenAI v1 endpoint with structured
output (`response_format` type `json_schema`, `strict`), as Microsoft documents it:
https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs
The SDK retries connection errors, 429 and 5xx (`llm_transport_retries`); a failure after that
raises `LLMUnavailable`.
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


class AzureOpenAIChat:
    def __init__(self, settings: Settings, http_client: httpx2.Client | None = None) -> None:
        if not settings.model_configured:
            raise LLMUnavailable("Azure OpenAI is not configured")
        assert settings.azure_openai_api_key is not None and settings.azure_openai_deployment
        self._settings = settings
        self._deployment = settings.azure_openai_deployment
        self._client = openai.OpenAI(
            base_url=settings.azure_openai_base_url,
            api_key=settings.azure_openai_api_key.get_secret_value(),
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
