"""Coverage criteria from a policy, with citations (PLAN.md Phase 2, Task 4).

`extract_criteria(payer, scenario, diagnosis, as_of)`:
1. picks the one policy of `payer` for `scenario` in force on `as_of` from `policies/manifest.json`
   ("CMS" names the CMS LCD);
2. retrieves its most relevant chunks with the hybrid search of `index.py`;
3. asks the model (`prompts/criteria_v<n>.txt`, default `criteria_v2`; strict structured output)
   for criteria, each with a name from the scenario's fixed list, a type, a threshold and unit, an
   optional OR group, an optional qualifier, the chunk it is stated in and a verbatim quote, plus
   requirements no name fits ("unmapped");
4. validates every entry. The document, section, effective date and policy version come from the
   cited chunk, never from the model. An entry that breaks a rule is dropped and listed as an issue;
   nothing is repaired by guessing:
   - `unknown_name`: the name is not in the scenario's list
   - `chunk_not_retrieved`: the cited chunk was not among the retrieved chunks
   - `quote_not_in_chunk`: the quote is not in that chunk (only runs of whitespace may differ)
   - `boolean_has_threshold`: a boolean criterion with a threshold or unit
   - `missing_threshold`: a min_number criterion without a threshold or unit, or a negative one
   - `threshold_not_in_quote`: the threshold is not in the quote, as digits or as a number word
   - `single_member_group`: an OR group with one member; the group is removed, the criterion kept
   - `qualifier_not_in_quote`: the qualifier (a part of the quote that narrows the criterion, such
     as which kind or how recent) is not in the quote; the qualifier is removed, the criterion kept
   An answer that is not JSON or does not fit the schema is retried once; if the retry fails too,
   the result is `needs_manual_entry` with no criteria.

    uv run python -m app.policy_rag.criteria --payer "Demo Payer C" --scenario lumbar_esi \
        --diagnosis "lumbar radiculopathy"
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from collections import Counter
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from app.config import Settings, get_settings
from app.extraction.prompts import Prompt, load_prompt, render_retry
from app.extraction.strict_schema import strict_schema
from app.llm import ChatModel, LLMReply, make_model
from app.policy_rag.corpus import POLICIES, contains_quote, load_json
from app.policy_rag.index import (
    AzureSearchBackend,
    Embedder,
    Hit,
    IndexBackend,
    OpenAIEmbedder,
    search,
)
from app.schemas.extraction import RunInfo

log = logging.getLogger(__name__)

Scenario = Literal["lumbar_esi", "knee_mri"]
Unit = Literal["weeks", "months"]
CMS = "CMS"
CRITERIA_PROMPT_VERSION = "criteria_v2"
RETRY_PROMPT_VERSION = "retry_v1"
SCHEMA_NAME = "CriteriaAnswer"
MAX_ATTEMPTS = 2
TOP_CHUNKS = 10
_ERROR_CHARS = 1500

TREATMENTS: dict[str, str] = {
    "lumbar_esi": "a lumbar epidural steroid injection",
    "knee_mri": "an MRI of the knee",
}
# Criterion names per scenario, with what each means. Lumbar names are the evidence fields of
# Phase 1, so criteria can be matched to extracted evidence; knee names are those of
# `policies/criteria.json`.
CRITERION_NAMES: dict[str, dict[str, str]] = {
    "lumbar_esi": {
        "imagingAvailable": "lumbar MRI or CT has been done or is available (boolean)",
        "physicalTherapyWeeks": "minimum duration of physical therapy (min_number)",
        "symptomsDurationMonths": "minimum duration of symptoms or pain (min_number)",
        "medicationTrial": "a trial of pain medication has been completed (boolean)",
        "functionalLimitation": "the pain limits function or daily activities (boolean)",
        "specialistEvaluation": "evaluation by a specialist (boolean)",
        "conservativeTreatmentFailed": "conservative treatment has failed (boolean)",
    },
    "knee_mri": {
        "kneeXrayCompleted": "knee X-rays or radiographs have been done (boolean)",
        "kneePainDuration": "minimum duration of knee pain or symptoms (min_number)",
        "physicalTherapyWeeks": "minimum duration of physical therapy (min_number)",
        "internalDerangementExamFinding": "an exam finding suggesting internal derangement "
        "(boolean)",
        "mechanicalSymptoms": "mechanical symptoms such as locking or catching (boolean)",
        "specialistEvaluation": "evaluation by a specialist (boolean)",
        "conservativeTreatmentFailed": "conservative treatment has failed (boolean)",
    },
}
_NUMBER_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
    9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
}  # fmt: skip

IssueCode = Literal[
    "unknown_name",
    "chunk_not_retrieved",
    "quote_not_in_chunk",
    "boolean_has_threshold",
    "missing_threshold",
    "threshold_not_in_quote",
    "single_member_group",
    "qualifier_not_in_quote",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


# What the model returns.
class CriterionDraft(_Strict):
    name: str
    type: Literal["boolean", "min_number"]
    threshold: float | None
    unit: Unit | None
    any_of_group: str | None
    qualifier: str | None
    chunk_id: str
    quote: str


class UnmappedDraft(_Strict):
    summary: str
    chunk_id: str
    quote: str


class CriteriaAnswer(_Strict):
    criteria: list[CriterionDraft]
    unmapped: list[UnmappedDraft]


# What the service returns.
class Citation(_Strict):
    doc_id: str
    chunk_id: str
    section: str
    quote: str


class Criterion(_Strict):
    name: str
    type: Literal["boolean", "min_number"]
    threshold: float | None
    unit: Unit | None
    any_of_group: str | None
    qualifier: str | None
    citation: Citation
    effective_date: date
    policy_version: str | None


class Unmapped(_Strict):
    summary: str
    citation: Citation


class CriteriaIssue(_Strict):
    code: IssueCode
    name: str
    message: str


class PolicyRef(_Strict):
    doc_id: str
    payer: str
    scenario: Scenario
    version: str | None
    effective_date: date


class CriteriaResult(_Strict):
    status: Literal["ok", "needs_manual_entry"]
    policy: PolicyRef
    retrieved: list[str]
    criteria: list[Criterion]
    unmapped: list[Unmapped]
    issues: list[CriteriaIssue]
    errors: list[str]
    run: RunInfo


class PolicyNotFound(LookupError):
    """No single policy of the payer for the scenario is in force on the date."""


def find_policy(payer: str, scenario: str, as_of: date, root: Any = POLICIES) -> PolicyRef:
    """The one policy of `payer` ("CMS" for the CMS LCD) for `scenario` in force on `as_of`."""
    found = []
    for doc in load_json(root / "manifest.json")["documents"]:
        is_payer = doc["source"] == "cms" if payer == CMS else doc.get("payer") == payer
        superseded = (doc.get("superseded_by") or {}).get("effective_date")
        in_force = date.fromisoformat(doc["effective_date"]) <= as_of and (
            superseded is None or date.fromisoformat(superseded) > as_of
        )
        if is_payer and doc["scenario"] == scenario and in_force:
            found.append(doc)
    if len(found) != 1:
        raise PolicyNotFound(
            f"{len(found)} policies of {payer} for {scenario} in force on {as_of}; need exactly 1"
        )
    doc = found[0]
    return PolicyRef(
        doc_id=doc["doc_id"],
        payer=payer,
        scenario=scenario,  # type: ignore[arg-type]
        version=doc.get("version"),
        effective_date=date.fromisoformat(doc["effective_date"]),
    )


def answer_schema(scenario: str) -> dict[str, Any]:
    """The strict schema of `CriteriaAnswer`, with `name` limited to the scenario's names."""
    schema = strict_schema(CriteriaAnswer)
    names = list(CRITERION_NAMES[scenario])
    schema["$defs"]["CriterionDraft"]["properties"]["name"] = {"type": "string", "enum": names}
    return schema


def render_prompt(prompt: Prompt, scenario: str, diagnosis: str, hits: list[Hit]) -> str:
    names = "\n".join(f"- {n}: {d}" for n, d in CRITERION_NAMES[scenario].items())
    chunks = "\n\n".join(f"[{h.chunk_id}] {_embed_text(h)}" for h in hits)
    values = {
        "{Treatment}": TREATMENTS[scenario],
        "{Diagnosis}": diagnosis,
        "{CriterionNames}": names,
        "{Chunks}": chunks,
    }
    text = prompt.text
    for placeholder, value in values.items():
        if text.count(placeholder) != 1:
            raise ValueError(f"{prompt.version} must contain {placeholder} exactly once")
        text = text.replace(placeholder, value)
    return text


def _embed_text(hit: Hit) -> str:
    from app.policy_rag.chunking import PATH_SEPARATOR

    return PATH_SEPARATOR.join(hit.section_path) + ": " + hit.text


def _threshold_in_quote(threshold: float, quote: str) -> bool:
    if threshold == int(threshold):
        n = int(threshold)
        word = _NUMBER_WORDS.get(n)
        if re.search(rf"(?<![\d.]){n}(?:\.0+)?(?![\d.])", quote):
            return True
        return word is not None and re.search(rf"\b{word}\b", quote, re.IGNORECASE) is not None
    return re.search(rf"(?<![\d.]){re.escape(repr(threshold))}(?![\d])", quote) is not None


def validate_answer(
    answer: CriteriaAnswer, scenario: str, hits: list[Hit]
) -> tuple[list[Criterion], list[Unmapped], list[CriteriaIssue]]:
    """Keep the entries that pass every rule (module docstring); list the others as issues."""
    by_id = {h.chunk_id: h for h in hits}
    issues: list[CriteriaIssue] = []

    def cite(name: str, chunk_id: str, quote: str) -> tuple[Citation, Hit] | None:
        hit = by_id.get(chunk_id)
        if hit is None:
            issues.append(CriteriaIssue(code="chunk_not_retrieved", name=name, message=chunk_id))
            return None
        if not contains_quote(hit.text, quote):
            issues.append(CriteriaIssue(code="quote_not_in_chunk", name=name, message=chunk_id))
            return None
        section = hit.section_path[1] if len(hit.section_path) > 1 else ""
        return Citation(doc_id=hit.doc_id, chunk_id=chunk_id, section=section, quote=quote), hit

    kept: list[Criterion] = []
    for c in answer.criteria:
        if c.name not in CRITERION_NAMES[scenario]:
            issues.append(CriteriaIssue(code="unknown_name", name=c.name, message=scenario))
            continue
        if c.type == "boolean" and (c.threshold is not None or c.unit is not None):
            issues.append(CriteriaIssue(code="boolean_has_threshold", name=c.name, message=""))
            continue
        if c.type == "min_number":
            if c.threshold is None or c.unit is None or c.threshold < 0:
                issues.append(CriteriaIssue(code="missing_threshold", name=c.name, message=""))
                continue
            if not _threshold_in_quote(c.threshold, c.quote):
                issues.append(
                    CriteriaIssue(
                        code="threshold_not_in_quote", name=c.name, message=str(c.threshold)
                    )
                )
                continue
        cited = cite(c.name, c.chunk_id, c.quote)
        if cited is None:
            continue
        citation, hit = cited
        qualifier = c.qualifier or None
        if qualifier is not None and not contains_quote(c.quote, qualifier):
            issues.append(
                CriteriaIssue(code="qualifier_not_in_quote", name=c.name, message=qualifier)
            )
            qualifier = None
        kept.append(
            Criterion(
                name=c.name,
                type=c.type,
                threshold=c.threshold,
                unit=c.unit,
                any_of_group=c.any_of_group,
                qualifier=qualifier,
                citation=citation,
                effective_date=hit.effective_date,
                policy_version=hit.version,
            )
        )

    sizes = Counter(k.any_of_group for k in kept if k.any_of_group is not None)
    for i, k in enumerate(kept):
        if k.any_of_group is not None and sizes[k.any_of_group] == 1:
            issues.append(
                CriteriaIssue(code="single_member_group", name=k.name, message=k.any_of_group)
            )
            kept[i] = k.model_copy(update={"any_of_group": None})

    unmapped: list[Unmapped] = []
    for u in answer.unmapped:
        cited = cite("unmapped", u.chunk_id, u.quote)
        if cited is not None:
            unmapped.append(Unmapped(summary=u.summary, citation=cited[0]))
    return kept, unmapped, issues


def _cost(settings: Settings, prompt_tokens: int, completion_tokens: int) -> float | None:
    if settings.llm_provider != "azure":
        return None
    if settings.price_input_per_mtok is None or settings.price_output_per_mtok is None:
        return None
    usd = (
        prompt_tokens * settings.price_input_per_mtok
        + completion_tokens * settings.price_output_per_mtok
    ) / 1_000_000
    return round(usd, 6)


def _parse(reply: LLMReply) -> CriteriaAnswer:
    if reply.refusal:
        raise ValueError(f"the model refused: {reply.refusal}")
    if not reply.content:
        raise ValueError("the answer was empty")
    try:
        return CriteriaAnswer.model_validate(json.loads(reply.content))
    except json.JSONDecodeError as e:
        raise ValueError(f"the answer is not valid JSON ({e.msg})") from e
    except ValidationError as e:
        raise ValueError(f"the answer does not fit the schema: {e}") from e


def extract_criteria(
    payer: str,
    scenario: str,
    diagnosis: str,
    as_of: date,
    *,
    model: ChatModel,
    backend: IndexBackend,
    embedder: Embedder,
    settings: Settings,
    prompt: Prompt | None = None,
) -> CriteriaResult:
    """Criteria of the policy in force, validated, with citations (module docstring)."""
    policy = find_policy(payer, scenario, as_of)
    query = f"coverage criteria for {TREATMENTS[scenario]} for {diagnosis}"
    hits = search(
        backend,
        embedder,
        query,
        scenario=scenario,
        as_of=as_of,
        doc_id=policy.doc_id,
        top=TOP_CHUNKS,
        semantic=settings.azure_search_semantic,
    )
    prompt = prompt or load_prompt(settings.prompts_dir, CRITERIA_PROMPT_VERSION)
    retry = load_prompt(settings.prompts_dir, RETRY_PROMPT_VERSION)
    schema = answer_schema(scenario)
    messages = [{"role": "user", "content": render_prompt(prompt, scenario, diagnosis, hits)}]
    errors: list[str] = []
    replies: list[LLMReply] = []
    answer: CriteriaAnswer | None = None
    for _ in range(MAX_ATTEMPTS):
        reply = model.complete_json(messages, schema, SCHEMA_NAME)
        replies.append(reply)
        try:
            answer = _parse(reply)
            break
        except ValueError as e:
            error = str(e)[:_ERROR_CHARS]
            errors.append(error)
            messages += [
                {"role": "assistant", "content": reply.content or ""},
                {"role": "user", "content": render_retry(retry, error)},
            ]

    criteria, unmapped, issues = (
        validate_answer(answer, scenario, hits) if answer is not None else ([], [], [])
    )
    prompt_tokens = sum(r.prompt_tokens for r in replies)
    completion_tokens = sum(r.completion_tokens for r in replies)
    run = RunInfo(
        provider=settings.llm_provider,
        prompt_version=prompt.version,
        prompt_sha256=prompt.sha256,
        model=replies[-1].model,
        deployment=model.deployment,
        attempts=len(replies),
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        latency_ms=round(sum(r.latency_ms for r in replies), 1),
        cost_usd=_cost(settings, prompt_tokens, completion_tokens),
    )
    log.info(
        "criteria status=%s doc=%s prompt=%s deployment=%s attempts=%d criteria=%d issues=%s",
        "ok" if answer else "needs_manual_entry",
        policy.doc_id,
        prompt.version,
        model.deployment,
        run.attempts,
        len(criteria),
        ",".join(i.code for i in issues) or "-",
    )
    return CriteriaResult(
        status="ok" if answer is not None else "needs_manual_entry",
        policy=policy,
        retrieved=[h.chunk_id for h in hits],
        criteria=criteria,
        unmapped=unmapped,
        issues=issues,
        errors=errors,
        run=run,
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Extract coverage criteria from one policy.")
    parser.add_argument("--payer", required=True, help='e.g. "Demo Payer C", or "CMS"')
    parser.add_argument("--scenario", required=True, choices=list(TREATMENTS))
    parser.add_argument("--diagnosis", required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args(argv)
    settings = get_settings()
    result = extract_criteria(
        args.payer,
        args.scenario,
        args.diagnosis,
        args.as_of,
        model=make_model(settings),
        backend=AzureSearchBackend(settings),
        embedder=OpenAIEmbedder(settings),
        settings=settings,
    )
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
