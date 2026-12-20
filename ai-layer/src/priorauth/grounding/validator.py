"""Check evidence quotes against source documents; ungrounded verdicts become 'unclear'."""

from __future__ import annotations

from collections.abc import Mapping

from priorauth.schemas.evidence import CriterionVerdict, EvidenceSpan, GroundingCheck, Verdict


def span_is_grounded(span: EvidenceSpan, documents: Mapping[str, str]) -> bool:
    text = documents.get(span.doc_id)
    if text is None or span.end > len(text):
        return False
    return text[span.start : span.end] == span.quote


def apply_grounding(verdict: CriterionVerdict, documents: Mapping[str, str]) -> CriterionVerdict:
    """Return the verdict with grounding_check set. Any failed quote downgrades it to 'unclear'."""
    if not verdict.evidence:
        return verdict.model_copy(update={"grounding_check": GroundingCheck.NOT_APPLICABLE})
    if all(span_is_grounded(s, documents) for s in verdict.evidence):
        return verdict.model_copy(update={"grounding_check": GroundingCheck.PASS})
    return verdict.model_copy(
        update={"grounding_check": GroundingCheck.FAIL, "verdict": Verdict.UNCLEAR}
    )
