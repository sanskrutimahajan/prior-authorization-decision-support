"""The two extraction scenarios: which scope, prompt and evidence schema each one uses.

A case's `scenario` (`evals/dataset.py`) names its profile. Lumbar ESI is the first scenario and
the service default; Knee MRI is the second (PLAN.md Phase 2 Task 7), with its own schema and
prompt so the lumbar ones stay unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.extraction.scope import KNEE_MRI, LUMBAR_ESI, Scope
from app.schemas.evidence import EvidenceExtraction, EvidenceSchema, KneeEvidenceExtraction


@dataclass(frozen=True)
class Profile:
    scenario: str
    scope: Scope
    schema: EvidenceSchema
    prompt_version: str | None  # None: the service default (`Settings.extract_prompt_version`)


PROFILES: dict[str, Profile] = {
    "lumbar_esi": Profile("lumbar_esi", LUMBAR_ESI, EvidenceExtraction, None),
    "knee_mri": Profile("knee_mri", KNEE_MRI, KneeEvidenceExtraction, "extract_knee_v4"),
}
