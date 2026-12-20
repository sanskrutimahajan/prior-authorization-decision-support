"""LLM provider protocol and the reproducible cache key (model digest + prompt version + input)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any, Protocol


class LLMError(RuntimeError):
    """A model call failed (transport error, timeout, or input refused); the caller decides how to
    report it."""


class LLMProvider(Protocol):
    @property
    def model_name(self) -> str: ...

    def model_digest(self) -> str: ...

    def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
        """Return raw model text expected to be JSON matching `schema`."""
        ...


def cache_key(model_digest: str, prompt_version: str, payload: Mapping[str, Any]) -> str:
    """Stable key: identical inputs give identical keys regardless of dict ordering."""
    body = json.dumps(
        {"model_digest": model_digest, "prompt_version": prompt_version, "input": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
