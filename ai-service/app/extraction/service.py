"""Extract evidence from one document: model call, validation, and the retry rule.

Retry rule (PLAN.md section 7): if the answer is not valid JSON, is refused, or fails the schema,
the model is asked once more with the error; if that fails too, the result is
`needs_manual_entry` with no evidence. Content rules (quotes, units, scopeMatch) never trigger a
retry: the validators fix them and list each change as an issue.
"""

from __future__ import annotations

import json
import logging

from app.config import Settings
from app.extraction.prompts import Prompt, load_prompt, render_extraction, render_retry
from app.extraction.scope import LUMBAR_ESI, Scope
from app.extraction.strict_schema import strict_schema
from app.extraction.validators import EvidenceSchemaError, validate_evidence
from app.llm import ChatModel, LLMReply
from app.schemas.evidence import AnyValidated, EvidenceExtraction, EvidenceSchema
from app.schemas.extraction import ExtractResult, RunInfo

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 2  # the first answer plus one retry
RETRY_PROMPT_VERSION = "retry_v1"
_ERROR_CHARS = 1500


def _cost(settings: Settings, prompt_tokens: int, completion_tokens: int) -> float | None:
    if settings.llm_provider != "azure":
        return None  # the prices are Azure's; a local model has no token price
    if settings.price_input_per_mtok is None or settings.price_output_per_mtok is None:
        return None
    usd = (
        prompt_tokens * settings.price_input_per_mtok
        + completion_tokens * settings.price_output_per_mtok
    ) / 1_000_000
    return round(usd, 6)


def _check(reply: LLMReply, document: str, scope: Scope, schema: EvidenceSchema) -> AnyValidated:
    if reply.refusal:
        raise EvidenceSchemaError(f"the model refused: {reply.refusal}")
    if not reply.content:
        raise EvidenceSchemaError("the answer was empty")
    try:
        raw = json.loads(reply.content)
    except json.JSONDecodeError as e:
        raise EvidenceSchemaError(f"the answer is not valid JSON ({e.msg})") from e
    return validate_evidence(raw, document, scope, schema)


def extract_evidence(
    document: str,
    model: ChatModel,
    settings: Settings,
    scope: Scope = LUMBAR_ESI,
    prompt: Prompt | None = None,
    schema: EvidenceSchema = EvidenceExtraction,
) -> ExtractResult:
    """`scope`, `prompt` and `schema` default to the lumbar scenario (`app.extraction.profiles`)."""
    prompt = prompt or load_prompt(settings.prompts_dir, settings.extract_prompt_version)
    retry = load_prompt(settings.prompts_dir, RETRY_PROMPT_VERSION)
    json_schema = strict_schema(schema)
    messages = [{"role": "user", "content": render_extraction(prompt, document)}]
    errors: list[str] = []
    replies: list[LLMReply] = []
    result: AnyValidated | None = None
    for _ in range(MAX_ATTEMPTS):
        reply = model.complete_json(messages, json_schema, schema.__name__)
        replies.append(reply)
        try:
            result = _check(reply, document, scope, schema)
            break
        except EvidenceSchemaError as e:
            error = str(e)[:_ERROR_CHARS]
            errors.append(error)
            messages += [
                {"role": "assistant", "content": reply.content or ""},
                {"role": "user", "content": render_retry(retry, error)},
            ]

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
    out = ExtractResult(
        status="ok" if result else "needs_manual_entry",
        evidence=result.evidence if result else None,
        issues=result.issues if result else [],
        errors=errors,
        run=run,
    )
    # one line per call; document text never goes to the logs
    log.info(
        "extract status=%s provider=%s prompt=%s model=%s deployment=%s attempts=%d tokens=%d+%d "
        "latency_ms=%.1f cost_usd=%s issues=%s",
        out.status,
        run.provider,
        run.prompt_version,
        run.model,
        run.deployment,
        run.attempts,
        run.prompt_tokens,
        run.completion_tokens,
        run.latency_ms,
        run.cost_usd,
        ",".join(i.code for i in out.issues) or "-",
    )
    return out
