"""Ollama adapter: local inference with JSON-schema constrained output.

Uses Ollama's HTTP API on the local machine (`/api/chat` with `format` set to a JSON schema, and
`/api/tags` for the model digest). Temperature, seed and context size come from settings, so runs
are reproducible for a given model digest.
"""

from __future__ import annotations

import json
from functools import cached_property
from typing import Any

import httpx

from priorauth.config import LLMSettings
from priorauth.llm.base import LLMError, post_with_retries


class OllamaError(LLMError):
    pass


class OllamaProvider:
    def __init__(self, settings: LLMSettings, client: httpx.Client | None = None) -> None:
        self._s = settings
        self._client = client or httpx.Client(
            base_url=settings.base_url, timeout=settings.timeout_s
        )

    @property
    def model_name(self) -> str:
        return self._s.model

    @cached_property
    def _digest(self) -> str:
        try:
            resp = self._client.get("/api/tags")
            resp.raise_for_status()
            models = resp.json().get("models", [])
        except (httpx.HTTPError, json.JSONDecodeError) as e:
            # an LLMError like every other model-server failure, so callers handle one type
            raise OllamaError(
                f"cannot read the model list from the Ollama server at {self._s.base_url}"
            ) from e
        for m in models:
            if m.get("name") == self._s.model or m.get("model") == self._s.model:
                return str(m["digest"])
        raise OllamaError(f"model {self._s.model!r} is not pulled in the local Ollama")

    def model_digest(self) -> str:
        return self._digest

    def options(self) -> dict[str, Any]:
        return {
            "temperature": self._s.temperature,
            "seed": self._s.seed,
            "num_ctx": self._s.ollama.num_ctx,
        }

    def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
        size = len(prompt) + len(json.dumps(schema))
        if size > self._s.max_prompt_chars:
            # Ollama silently drops input beyond the context window; fail loudly instead.
            raise OllamaError(
                f"prompt of {size} characters exceeds llm.max_prompt_chars "
                f"({self._s.max_prompt_chars}); the document would be truncated"
            )
        body = {
            "model": self._s.model,
            "messages": [{"role": "user", "content": prompt}],
            "format": schema,
            "options": self.options(),
            "stream": False,
        }
        data = post_with_retries(
            self._client,
            "/api/chat",
            body,
            attempts=self._s.max_retries + 1,
            backoff_s=self._s.retry_backoff_s,
            error=OllamaError,
        )
        try:
            return str(data["message"]["content"])
        except (KeyError, TypeError) as e:
            raise OllamaError("Ollama response has no message content") from e
