"""File cache for LLM responses, keyed by model digest, prompt version and the full input."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from priorauth.llm.base import LLMProvider, cache_key


class CachedProvider:
    """Wraps a provider: same digest, prompt version, prompt, schema and options hit the cache."""

    def __init__(
        self,
        inner: LLMProvider,
        cache_dir: Path,
        prompt_version: str,
        options: dict[str, Any] | None = None,
    ) -> None:
        self.inner = inner
        self.cache_dir = cache_dir
        self.prompt_version = prompt_version
        self.options = options or {}
        self.hits = 0
        self.misses = 0

    @property
    def model_name(self) -> str:
        return self.inner.model_name

    def model_digest(self) -> str:
        return self.inner.model_digest()

    def complete_json(self, prompt: str, *, schema: dict[str, Any]) -> str:
        key = cache_key(
            self.inner.model_digest(),
            self.prompt_version,
            {"prompt": prompt, "schema": schema, "options": self.options},
        )
        path = self.cache_dir / key[:2] / f"{key}.json"
        if path.exists():
            self.hits += 1
            return path.read_text(encoding="utf-8")
        self.misses += 1
        out = self.inner.complete_json(prompt, schema=schema)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(out, encoding="utf-8")
        return out
