"""LLM provider protocol and the reproducible cache key (model digest + prompt version + input)."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Mapping
from typing import Any, Protocol

import httpx


class LLMError(RuntimeError):
    """A model call failed (transport error, timeout, or input refused); the caller decides how to
    report it."""


def post_with_retries(
    client: httpx.Client,
    path: str,
    body: dict[str, Any],
    *,
    attempts: int,
    backoff_s: float,
    error: type[LLMError],
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """POST `body` and return the decoded JSON response.

    Only failures that can pass are retried: transport errors (including timeouts) and 5xx
    responses, waiting backoff_s, 2 * backoff_s, ... between attempts. A 4xx response (for example
    a model that is not loaded) or a body that is not JSON fails at once: sending the same request
    again would get the same answer.
    """
    last: Exception | None = None
    for attempt in range(attempts):
        if attempt:
            sleep(backoff_s * 2 ** (attempt - 1))
        try:
            resp = client.post(path, json=body)
        except httpx.TransportError as e:
            last = e
            continue
        if resp.status_code >= 500:
            last = error(f"HTTP {resp.status_code} from the model server")
            continue
        if resp.is_error:
            raise error(
                f"model server refused the request: HTTP {resp.status_code}: {resp.text[:200]}"
            )
        try:
            return resp.json()
        except json.JSONDecodeError as e:
            raise error("model server response is not JSON") from e
    raise error(f"model call failed after {attempts} attempts") from last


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
