"""Choose the model adapter from settings, and refuse any model server outside the local network.

Every caller (evaluation runner, later the worker) gets its provider here, so no code outside `llm/`
names a specific model server. Patient data must never reach a third-party model provider (binding
rule 6, ADR 001): the server address must be loopback, a private-network address, or a host name
the site lists in `llm.allowed_hosts` (for example a Compose service name on an internal network).
"""

from __future__ import annotations

import ipaddress
from typing import Any
from urllib.parse import urlparse

import httpx

from priorauth.config import LLMSettings
from priorauth.llm.base import LLMProvider


class NonLocalModelServerError(ValueError):
    pass


def check_local(base_url: str, allowed_hosts: list[str]) -> None:
    host = urlparse(base_url).hostname
    if not host:
        raise NonLocalModelServerError(f"llm.base_url has no host: {base_url!r}")
    if host == "localhost" or host in allowed_hosts:
        return
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        raise NonLocalModelServerError(
            f"model server host {host!r} is not an IP address, not localhost and not in "
            "llm.allowed_hosts; patient data may only go to a local model server"
        ) from None
    if not (ip.is_loopback or ip.is_private) or ip.is_unspecified:
        raise NonLocalModelServerError(
            f"model server address {host} is not loopback or private; patient data may only go "
            "to a local model server"
        )


def make_provider(settings: LLMSettings, client: httpx.Client | None = None) -> LLMProvider:
    check_local(settings.base_url, settings.allowed_hosts)
    if settings.provider == "ollama":
        from priorauth.llm.ollama import OllamaProvider

        return OllamaProvider(settings, client)
    from priorauth.llm.openai_compatible import OpenAICompatibleProvider

    return OpenAICompatibleProvider(settings, client)


def provider_options(provider: Any) -> dict[str, Any]:
    """The decoding options a provider sends (part of the cache key and of run metadata)."""
    options = getattr(provider, "options", None)
    return dict(options()) if callable(options) else {}
