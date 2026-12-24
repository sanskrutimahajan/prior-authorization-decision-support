"""A scripted stand-in for the model: returns prepared answers and records what it was sent."""

from __future__ import annotations

from typing import Any

from app.llm import LLMReply, LLMUnavailable


def reply(content: str | None, refusal: str | None = None) -> LLMReply:
    return LLMReply(
        content=content,
        refusal=refusal,
        model="fake-model-2026-01-01",
        prompt_tokens=100,
        completion_tokens=20,
        latency_ms=5.0,
    )


class FakeModel:
    def __init__(self, replies: list[LLMReply | Exception]) -> None:
        self.replies = list(replies)
        self.calls: list[list[dict[str, str]]] = []
        self.schemas: list[dict[str, Any]] = []

    @property
    def deployment(self) -> str:
        return "fake-deployment"

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        self.calls.append([dict(m) for m in messages])
        self.schemas.append(schema)
        nxt = self.replies.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


__all__ = ["FakeModel", "LLMUnavailable", "reply"]
