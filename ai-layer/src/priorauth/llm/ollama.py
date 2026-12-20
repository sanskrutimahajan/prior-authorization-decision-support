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
from priorauth.llm.base import LLMError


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
        resp = self._client.get("/api/tags")
        resp.raise_for_status()
        for m in resp.json().get("models", []):
            if m.get("name") == self._s.model or m.get("model") == self._s.model:
                return str(m["digest"])
        raise OllamaError(f"model {self._s.model!r} is not pulled in the local Ollama")

    def model_digest(self) -> str:
        return self._digest

    def options(self) -> dict[str, Any]:
        return {
            "temperature": self._s.temperature,
            "seed": self._s.seed,
            "num_ctx": self._s.num_ctx,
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
        last: Exception | None = None
        for _ in range(self._s.max_retries + 1):
            try:
                resp = self._client.post("/api/chat", json=body)
                resp.raise_for_status()
                return str(resp.json()["message"]["content"])
            except (
                httpx.TransportError,
                httpx.HTTPStatusError,
                KeyError,
                json.JSONDecodeError,
            ) as e:
                last = e
        raise OllamaError(f"Ollama call failed after {self._s.max_retries + 1} attempts") from last
