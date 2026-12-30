"""Request and response of the /extract endpoint."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evidence import EvidenceExtraction, KneeEvidenceExtraction, ValidationIssue


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExtractRequest(_Strict):
    document_text: str = Field(min_length=1)


class RunInfo(_Strict):
    """Recorded for every call (PLAN.md section 7). Cost is null when no prices are configured."""

    provider: Literal["azure", "local"]
    prompt_version: str
    prompt_sha256: str
    model: str
    deployment: str
    attempts: int
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    cost_usd: float | None


class ExtractResult(_Strict):
    """`ok`: validated evidence for a reviewer to confirm.

    `needs_manual_entry`: no usable answer after one retry; evidence is null and `errors` says
    why. Unvalidated output is never returned.
    """

    status: Literal["ok", "needs_manual_entry"]
    evidence: EvidenceExtraction | KneeEvidenceExtraction | None
    issues: list[ValidationIssue]
    errors: list[str]
    run: RunInfo
