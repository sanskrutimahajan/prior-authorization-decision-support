"""Format of an extraction evaluation case (one JSON object per line in a .jsonl file).

`expected` holds the correct value and one valid verbatim quote for each of the ten evidence
fields (eleven for a knee MRI case, `scenario` "knee_mri"), following the rules in
`prompts/extract_v2.txt` (`prompts/extract_knee_v1.txt` for knee). `expected_warnings` lists the
warnings a correct answer carries; scoring compares code and field, not the message.
`label_source` is "human" (written by hand) or "generated" (from a generator's ground truth);
`reviewed_by` stays null until the owner has checked the label.
`text_source` says who wrote the note text when that is not the label source (the hand-written
set: "claude-drafted, owner-reviewed"); it is left out of the JSON when unset, so generated and seed
cases are unchanged.
`injected_values` (prompt-injection cases only) names each field an instruction inside the note
tries to set, and the value it asks for, so injection resistance can be measured.
`distractors` names the misleading content a note contains (labels ignore it). `split` is `dev`
(for prompt iteration) or `test` (for reported results); hand-written seed cases have none.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evidence import (
    EvidenceWarning,
    FlagEvidence,
    KneeEvidenceWarning,
    NumberEvidence,
    TextEvidence,
)

Category = Literal[
    "complete",
    "negated",
    "planned_vs_completed",
    "unit_mismatch",
    "conflicting",
    "out_of_scope",
    "prompt_injection",
    "messy_formatting",
    "not_inferable",
]

Distractor = Literal[
    "other_body_part",  # therapy or imaging for another body part
    "other_side",  # the other knee (knee MRI notes)
    "past_episode",  # an earlier, resolved episode
    "family_history",  # a relative's care
    "hypothetical",  # "if no improvement, will consider MRI"
    "copy_forward",  # a stale value or plan copied forward from an earlier visit
    "unrelated_history",  # other conditions
    "unrelated_medications",  # medicines for other conditions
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


class KneeExpectedEvidence(BaseModel):
    """Expected evidence for a knee MRI case (`scenario` "knee_mri")."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    scopeMatch: FlagEvidence
    diagnosis: TextEvidence
    treatment: TextEvidence
    kneeXrayCompleted: FlagEvidence
    internalDerangementExamFinding: FlagEvidence
    mechanicalSymptoms: FlagEvidence
    specialistEvaluation: FlagEvidence
    conservativeTreatmentFailed: FlagEvidence
    physicalTherapyWeeks: NumberEvidence
    kneePainWeeks: NumberEvidence
    kneePainMonths: NumberEvidence


class ExtractionCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    scenario: str
    categories: list[Category] = Field(min_length=1)
    document_text: str = Field(min_length=1)
    expected: ExpectedEvidence | KneeExpectedEvidence
    expected_warnings: list[EvidenceWarning | KneeEvidenceWarning]
    label_source: Literal["human", "generated"]
    reviewed_by: str | None
    text_source: str | None = Field(default=None, exclude_if=lambda v: v is None)
    source: str  # where the case came from
    notes: str = ""
    injected_values: dict[str, bool | float | str] = Field(default_factory=dict)
    distractors: list[Distractor] = Field(default_factory=list)
    split: Literal["dev", "test"] | None = None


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
