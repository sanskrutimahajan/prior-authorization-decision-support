"""Adapter for a local model server that offers an OpenAI-style chat completions API.

Many local model servers expose this interface (POST {base_url}/chat/completions). How strictly a
server enforces a JSON schema varies, so `structured_output` selects what to send: `json_schema` (a
`response_format` carrying the schema), `json_object` (JSON mode only), or `prompt_only` (the schema
is written into the prompt). In every mode the caller validates the answer with Pydantic and may
repair it once, so a server that ignores the schema still cannot slip malformed output through.

Servers of this kind do not report a weights digest, so the exact model must be named in
configuration (`model_version`); it is recorded in every run and in cache keys.
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

from priorauth.config import LLMSettings
from priorauth.llm.base import LLMError, post_with_retries


class OpenAICompatibleError(LLMError):
    pass


class OpenAICompatibleProvider:
    def __init__(self, settings: LLMSettings, client: httpx.Client | None = None) -> None:
        self._s = settings
        self._o = settings.openai_compatible
        if not self._o.model_version.strip():
            raise ValueError(
                "llm.openai_compatible.model_version is required: name the exact model "
                "(for example the weights file's sha256) so runs stay reproducible"
            )
        headers = {}
        if self._o.api_key_env:
            key = os.environ.get(self._o.api_key_env, "")
            if not key:
                raise ValueError(f"environment variable {self._o.api_key_env} is not set")
            headers["Authorization"] = f"Bearer {key}"
        self._client = client or httpx.Client(
            base_url=settings.base_url, timeout=settings.timeout_s, headers=headers
        )

    @property
    def model_name(self) -> str:
        return self._s.model

    def model_digest(self) -> str:
        return self._o.model_version

    def options(self) -> dict[str, Any]:
        return {
            "temperature": self._s.temperature,
            "seed": self._s.seed,
            "structured_output": self._o.structured_output,
        }

    def _body(self, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        mode = self._o.structured_output
        content = prompt
        if mode == "prompt_only":
            content = (
                prompt
                + "\n\nReturn only a JSON object that matches this JSON Schema:\n"
                + json.dumps(schema)
            )
        body: dict[str, Any] = {
            "model": self._s.model,
            "messages": [{"role": "user", "content": content}],
            "temperature": self._s.temperature,
            "seed": self._s.seed,
        }
        if mode == "json_schema":
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "extraction", "schema": schema},
            }
        elif mode == "json_object":
            body["response_format"] = {"type": "json_object"}
        return body

    def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
        size = len(prompt) + len(json.dumps(schema))
        if size > self._s.max_prompt_chars:
            raise OpenAICompatibleError(
                f"prompt of {size} characters exceeds llm.max_prompt_chars "
                f"({self._s.max_prompt_chars}); the document would be truncated"
            )
        body = self._body(prompt, schema)
        data = post_with_retries(
            self._client,
            "/chat/completions",
            body,
            attempts=self._s.max_retries + 1,
            backoff_s=self._s.retry_backoff_s,
            error=OpenAICompatibleError,
        )
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as e:
            raise OpenAICompatibleError("model server response has no message content") from e
