from __future__ import annotations

from priorauth.grounding.validator import apply_grounding, span_is_grounded
from priorauth.schemas.evidence import CriterionVerdict, EvidenceSpan, GroundingCheck, Verdict
from priorauth.schemas.policy import PolicyRef

DOCS = {"sleep_report_017": "Study summary. AHI 11.2 events/hour. End."}
GOOD = EvidenceSpan(doc_id="sleep_report_017", start=15, end=35, quote="AHI 11.2 events/hour")


def make(verdict: Verdict, evidence: list[EvidenceSpan]) -> CriterionVerdict:
    return CriterionVerdict(
        run_id="r1",
        case_id="cpap_017",
        criterion_id="CPAP-05",
        checklist_version="cpap-v1.1",
        policy_ref=PolicyRef(doc="NCD 240.4", section="B.5.b"),
        verdict=verdict,
        evidence=evidence,
        model="qwen2.5:7b-instruct@sha256:test",
        prompt_version="extract-v1",
    )


def test_exact_span_is_grounded() -> None:
    assert span_is_grounded(GOOD, DOCS)


def test_wrong_offsets_unknown_doc_and_out_of_range_fail() -> None:
    shifted = GOOD.model_copy(update={"start": 14, "end": 34})
    unknown = GOOD.model_copy(update={"doc_id": "nope"})
    past_end = GOOD.model_copy(update={"start": 100, "end": 120})
    assert not span_is_grounded(shifted, DOCS)
    assert not span_is_grounded(unknown, DOCS)
    assert not span_is_grounded(past_end, DOCS)


def test_grounded_met_passes() -> None:
    out = apply_grounding(make(Verdict.MET, [GOOD]), DOCS)
    assert (out.verdict, out.grounding_check) == (Verdict.MET, GroundingCheck.PASS)


def test_fabricated_quote_downgrades_to_unclear() -> None:
    fake = EvidenceSpan(doc_id="sleep_report_017", start=15, end=35, quote="AHI 16.0 events/hour")
    out = apply_grounding(make(Verdict.MET, [GOOD, fake]), DOCS)
    assert (out.verdict, out.grounding_check) == (Verdict.UNCLEAR, GroundingCheck.FAIL)


def test_no_evidence_is_not_applicable() -> None:
    out = apply_grounding(make(Verdict.MISSING, []), DOCS)
    assert (out.verdict, out.grounding_check) == (Verdict.MISSING, GroundingCheck.NOT_APPLICABLE)
