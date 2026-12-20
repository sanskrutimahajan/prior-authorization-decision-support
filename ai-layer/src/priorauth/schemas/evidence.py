"""Per-criterion verdicts with exact, located evidence quotes, and the case result."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from priorauth.schemas.policy import CRITERION_ID, PolicyRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Verdict(StrEnum):
    MET = "met"
    MISSING = "missing"
    UNCLEAR = "unclear"


class GroundingCheck(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    NOT_APPLICABLE = "not_applicable"  # no quote to check (e.g. "missing" with no evidence)
    PENDING = "pending"  # not yet validated


class CaseResult(StrEnum):
    COMPLETE = "documentation_complete"
    INCOMPLETE = "documentation_incomplete"


class EvidenceSpan(_Strict):
    doc_id: str = Field(min_length=1)
    start: int = Field(ge=0)
    end: int
    quote: str = Field(min_length=1)

    @model_validator(mode="after")
    def _span_matches_quote(self) -> EvidenceSpan:
        if self.end - self.start != len(self.quote):
            raise ValueError("end - start must equal len(quote)")
        return self


class CriterionVerdict(_Strict):
    run_id: str
    case_id: str
    criterion_id: str = Field(pattern=CRITERION_ID)
    checklist_version: str
    policy_ref: PolicyRef
    verdict: Verdict
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    grounding_check: GroundingCheck = GroundingCheck.PENDING
    model: str
    prompt_version: str
    rationale: str | None = None

    @model_validator(mode="after")
    def _met_needs_evidence(self) -> CriterionVerdict:
        if self.verdict is Verdict.MET and not self.evidence:
            raise ValueError("a 'met' verdict must carry at least one evidence quote")
        return self


class CaseOutcome(_Strict):
    run_id: str
    case_id: str
    checklist_version: str
    result: CaseResult
    not_met: list[str]  # criterion ids whose verdict blocked completeness
    verdicts: list[CriterionVerdict]
