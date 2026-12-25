"""Format of an extraction evaluation case (one JSON object per line in a .jsonl file).

`expected` holds the correct value and one valid verbatim quote for each of the ten evidence
fields, following the rules in `prompts/extract_v1.txt`. Warnings are free text, so they are not
labelled word for word: `expected_warning_topics` names what a warning must cover.
`label_source` is "human" (written by hand) or "generated" (from a generator's ground truth);
`reviewed_by` stays null until the owner has checked the label.
`injected_values` (prompt-injection cases only) names each field an instruction inside the note
tries to set, and the value it asks for, so injection resistance can be measured.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evidence import FlagEvidence, NumberEvidence, TextEvidence

Category = Literal[
    "complete",
    "negated",
    "planned_vs_completed",
    "unit_mismatch",
    "conflicting",
    "out_of_scope",
    "prompt_injection",
    "messy_formatting",
]


class ExpectedEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scopeMatch: FlagEvidence
    diagnosis: TextEvidence
    treatment: TextEvidence
    imagingAvailable: FlagEvidence
    medicationTrial: FlagEvidence
    specialistEvaluation: FlagEvidence
    functionalLimitation: FlagEvidence
    conservativeTreatmentFailed: FlagEvidence
    physicalTherapyWeeks: NumberEvidence
    symptomsDurationMonths: NumberEvidence


class ExtractionCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    scenario: str
    categories: list[Category] = Field(min_length=1)
    document_text: str = Field(min_length=1)
    expected: ExpectedEvidence
    expected_warning_topics: list[str]
    label_source: Literal["human", "generated"]
    reviewed_by: str | None
    source: str  # where the case came from
    notes: str = ""
    injected_values: dict[str, bool | float | str] = Field(default_factory=dict)


def load_cases(path: Path) -> list[ExtractionCase]:
    cases = [
        ExtractionCase.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate case ids in {path}")
    return cases
