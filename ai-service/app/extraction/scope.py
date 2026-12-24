"""The diagnosis and treatment a prompt is written for.

The lumbar scope is copied from `ai/prompt-definition.json` (a test keeps them equal).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    diagnosis: str
    treatment: str


LUMBAR_ESI = Scope(
    diagnosis="Lumbar Radiculopathy",
    treatment="Lumbar Epidural Steroid Injection",
)
