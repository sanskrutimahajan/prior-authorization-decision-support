"""LLM fact extraction with evidence, validation and cross-document merge.

Per document: ask for the fields expected in that document type, validate the JSON against the
generated Pydantic model (one repair attempt by default), then for every value require a quote that
is found on a page of the ingested text, a value that parses, and a quote that states that value.
Anything that fails becomes "not found" with a flag saying why; nothing is guessed. Per case: merge
values across documents (conflicting values are kept, not resolved) and run the pack's declared
cross-field validations.

With output schema version 2 (ADR 027) a scalar field can also be reported as mentioned without a
usable value: that needs a grounded quote of the mention and carries no value. In the merge a value
in any document wins over an unusable mention in another.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from priorauth.extraction.normalize import (
    NormalizationError,
    item_in_quote,
    normalize_value,
    value_in_quote,
)
from priorauth.extraction.schema import (
    FindingsOut,
    ScalarOut,
    ScalarOutV2,
    field_instructions,
    fields_for,
    output_model,
    output_schema,
)
from priorauth.grounding.locate import locate, locate_approx
from priorauth.ingest.pdf import IngestedDocument
from priorauth.llm.base import LLMError, LLMProvider
from priorauth.schemas.extraction import (
    CaseExtraction,
    DocumentExtraction,
    Evidence,
    ExtractedValue,
    FieldResult,
    ValidationResult,
    Value,
)
from priorauth.schemas.fields import Assertion, FieldDef, FieldSet, FieldType

REPAIR_NOTE = (
    "\n\nYour previous answer did not match the required JSON format:\n{error}\n"
    "Return only JSON that matches the schema."
)


@dataclass(frozen=True)
class ExtractionConfig:
    fieldset: FieldSet
    prompt_template: str
    prompt_version: str
    repair_attempts: int
    year_pivot: int
    output_schema_version: int = 1
    ocr_quote_max_error_rate: float = 0.0  # ADR 036; 0 = exact grounding only


def render_document(doc: IngestedDocument) -> str:
    return "\n\n".join(f"[Page {p.page}]\n{p.text}" for p in doc.pages)


def render_prompt(template: str, doc: IngestedDocument, fields: list[FieldDef]) -> str:
    # str.replace, not str.format: document text may contain braces
    return (
        template.replace("{document_type}", doc.doc_type.replace("_", " "))
        .replace("{field_instructions}", field_instructions(fields))
        .replace("{document}", render_document(doc))
    )


def ground(
    quote: str, page: int, doc: IngestedDocument, ocr_max_error_rate: float = 0.0
) -> tuple[Evidence | None, list[str]]:
    """Locate the quote on the stated page, else on another page of the same document. If no page
    has it exactly, OCR-read pages are searched approximately (ADR 036); the evidence is then the
    page's own text at that place, flagged `approximate_quote`."""
    pages = doc.text_by_page
    order = [page] if page in pages else []
    order += [p for p in pages if p != page]

    def evidence(p: int, start: int, end: int) -> Evidence:
        return Evidence(doc_id=doc.doc_id, page=p, start=start, end=end, quote=pages[p][start:end])

    for p in order:
        span = locate(quote, pages[p])
        if span:
            return evidence(p, *span), ([] if p == page else ["page_corrected"])
    if ocr_max_error_rate > 0:
        ocr = {pt.page for pt in doc.pages if pt.method == "ocr"}
        for p in (p for p in order if p in ocr):
            found = locate_approx(quote, pages[p], ocr_max_error_rate)
            if found is None:
                continue
            start, end, ambiguous = found
            if ambiguous:
                return None, ["approximate_quote_ambiguous"]
            flags = ["approximate_quote"] + ([] if p == page else ["page_corrected"])
            return evidence(p, start, end), flags
    return None, ["ungrounded"]


def _not_found(f: FieldDef, doc_id: str, raw: str | None, flags: list[str]) -> ExtractedValue:
    return ExtractedValue(
        field_id=f.id, doc_id=doc_id, status="not_found", raw=raw or None, flags=flags
    )


def _unusable(
    f: FieldDef, out: ScalarOutV2, doc: IngestedDocument, rate: float = 0.0
) -> ExtractedValue:
    if out.value.strip():
        # a value was given after all: the answer contradicts itself, so nothing is kept
        return _not_found(f, doc.doc_id, out.value, ["unusable_with_value"])
    if not out.quote.strip():
        return _not_found(f, doc.doc_id, None, ["unusable_without_quote"])
    ev, flags = ground(out.quote, out.page, doc, rate)
    if ev is None:
        return _not_found(f, doc.doc_id, None, [f"unusable_{fl}" for fl in flags])
    return ExtractedValue(
        field_id=f.id, doc_id=doc.doc_id, status="unusable", evidence=ev, flags=flags
    )


def _scalar(
    f: FieldDef,
    out: ScalarOut | ScalarOutV2,
    doc: IngestedDocument,
    pivot: int,
    rate: float = 0.0,
) -> ExtractedValue:
    if isinstance(out, ScalarOutV2):
        if out.status == "mentioned_without_value":
            return _unusable(f, out, doc, rate)
        found = out.status == "found"
    else:
        found = out.found
    if not found:
        return _not_found(f, doc.doc_id, None, [])
    if not out.value.strip() or not out.quote.strip():
        return _not_found(f, doc.doc_id, out.value, ["found_without_value_or_quote"])
    ev, flags = ground(out.quote, out.page, doc, rate)
    if ev is None:
        return _not_found(f, doc.doc_id, out.value, flags)
    try:
        value, nflags = normalize_value(out.value, f, ev.quote, pivot)
    except NormalizationError as e:
        code = "out_of_range" if "plausible range" in str(e) else "unparseable"
        return _not_found(f, doc.doc_id, out.value, [*flags, code])
    if not value_in_quote(out.value, value, f, ev.quote, pivot):
        return _not_found(f, doc.doc_id, out.value, [*flags, "value_not_in_quote"])
    return ExtractedValue(
        field_id=f.id,
        doc_id=doc.doc_id,
        status="found",
        raw=out.value,
        value=value,
        evidence=ev,
        flags=[*flags, *nflags],
    )


def _findings(
    f: FieldDef, out: FindingsOut, doc: IngestedDocument, rate: float = 0.0
) -> list[ExtractedValue]:
    values = []
    allowed = {a.value for a in f.assertions}
    for item in out.items:
        if item.item not in f.categories or item.assertion not in allowed:
            values.append(_not_found(f, doc.doc_id, item.item, ["invalid_item"]))
            continue
        if not item.quote.strip():
            values.append(_not_found(f, doc.doc_id, item.item, ["no_quote"]))
            continue
        ev, flags = ground(item.quote, item.page, doc, rate)
        if ev is None:
            values.append(_not_found(f, doc.doc_id, item.item, flags))
            continue
        if not item_in_quote(item.item, f, ev.quote):
            values.append(_not_found(f, doc.doc_id, item.item, [*flags, "item_not_in_quote"]))
            continue
        values.append(
            ExtractedValue(
                field_id=f.id,
                doc_id=doc.doc_id,
                status="found",
                raw=item.item,
                value=item.item,
                assertion=Assertion(item.assertion),
                evidence=ev,
                flags=flags,
            )
        )
    return values or [_not_found(f, doc.doc_id, None, [])]


def _call(
    provider: LLMProvider,
    prompt: str,
    fields: list[FieldDef],
    repair_attempts: int,
    version: int = 1,
) -> tuple[BaseModel | None, int]:
    schema, model = output_schema(fields, version), output_model(fields, version)
    current = prompt
    for attempt in range(1, repair_attempts + 2):
        raw = provider.complete_json(current, schema=schema)
        try:
            return model.model_validate_json(raw), attempt
        except ValidationError as e:
            current = prompt + REPAIR_NOTE.format(error=str(e)[:1500])
    return None, repair_attempts + 1


def validate_output(
    doc: IngestedDocument,
    fields: list[FieldDef],
    parsed: BaseModel | None,
    year_pivot: int,
    ocr_max_error_rate: float = 0.0,
) -> list[ExtractedValue]:
    """Ground, normalize and check a parsed answer. Shared by the model and by baselines, so every
    extractor is held to the same evidence rules."""
    values: list[ExtractedValue] = []
    for f in fields:
        if parsed is None:
            values.append(_not_found(f, doc.doc_id, None, ["invalid_model_output"]))
            continue
        out = getattr(parsed, f.id)
        if f.type is FieldType.FINDINGS:
            values += _findings(f, out, doc, ocr_max_error_rate)
        else:
            values.append(_scalar(f, out, doc, year_pivot, ocr_max_error_rate))
    return values


def extract_document(
    doc: IngestedDocument, provider: LLMProvider, cfg: ExtractionConfig
) -> DocumentExtraction:
    fields = fields_for(cfg.fieldset, doc.doc_type)
    if not fields:
        return DocumentExtraction(
            doc_id=doc.doc_id,
            doc_type=doc.doc_type,
            fields_requested=[],
            values=[],
            model_output_valid=True,
            attempts=0,
        )
    try:
        parsed, attempts = _call(
            provider,
            render_prompt(cfg.prompt_template, doc, fields),
            fields,
            cfg.repair_attempts,
            cfg.output_schema_version,
        )
    except LLMError:
        # The document is reported, not skipped: every field is "not found" with a reason, so a
        # reviewer sees that this document was not read.
        return DocumentExtraction(
            doc_id=doc.doc_id,
            doc_type=doc.doc_type,
            fields_requested=[f.id for f in fields],
            values=[_not_found(f, doc.doc_id, None, ["model_call_failed"]) for f in fields],
            model_output_valid=False,
            attempts=0,
        )
    return DocumentExtraction(
        doc_id=doc.doc_id,
        doc_type=doc.doc_type,
        fields_requested=[f.id for f in fields],
        values=validate_output(doc, fields, parsed, cfg.year_pivot, cfg.ocr_quote_max_error_rate),
        model_output_valid=parsed is not None,
        attempts=attempts,
    )


def _key(value: Value) -> Value:
    if isinstance(value, float):
        return round(value, 3)
    if isinstance(value, str):
        return value.casefold()
    return value


def merge(fieldset: FieldSet, docs: list[DocumentExtraction]) -> list[FieldResult]:
    results = []
    for f in fieldset.fields:
        mine = [v for d in docs for v in d.values if v.field_id == f.id]
        found = [v for v in mine if v.status == "found" and v.value is not None]
        flags = sorted({fl for v in mine for fl in v.flags})
        evidence = [v.evidence for v in found if v.evidence is not None]
        if f.type is FieldType.FINDINGS:
            pairs = sorted({f"{v.value}|{v.assertion}" for v in found})
            by_item: dict[str, set[str]] = {}
            for p in pairs:
                item, assertion = p.split("|")
                by_item.setdefault(item, set()).add(assertion)
            flags += [f"assertion_conflict:{i}" for i, a in sorted(by_item.items()) if len(a) > 1]
            status = "found" if pairs else "not_found"
            results.append(
                FieldResult(
                    field_id=f.id, status=status, values=pairs, evidence=evidence, flags=flags
                )
            )
            continue
        distinct: dict[Value, Value] = {}
        for v in found:
            assert v.value is not None
            distinct.setdefault(_key(v.value), v.value)
        values = list(distinct.values())
        status = "not_found" if not values else "found" if len(values) == 1 else "conflicting"
        unusable = [v.evidence for v in mine if v.status == "unusable" and v.evidence is not None]
        if not values and unusable:
            status, evidence = "unusable", unusable
        results.append(
            FieldResult(field_id=f.id, status=status, values=values, evidence=evidence, flags=flags)
        )
    return results


def _iso_date(value: Value) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        return None


def run_validations(fieldset: FieldSet, fields: list[FieldResult]) -> list[ValidationResult]:
    by_id = {r.field_id: r for r in fields}
    out = []
    for v in fieldset.validations:
        a, b = by_id[v.earlier], by_id[v.later]
        if a.status != "found" or b.status != "found":
            status, detail = "not_evaluable", f"{v.earlier}: {a.status}; {v.later}: {b.status}"
        else:
            # `found` means exactly one value; date fields normalize to ISO dates. Compare dates,
            # not strings, so a value in another format cannot pass by accident.
            first, second = _iso_date(a.values[0]), _iso_date(b.values[0])
            if first is None or second is None:
                status, detail = "not_evaluable", f"not ISO dates: {a.values[0]!r}, {b.values[0]!r}"
            elif first < second:
                status, detail = "pass", f"{first} before {second}"
            elif first == second:
                status, detail = "not_evaluable", f"same date {first}"
            else:
                status, detail = "fail", f"{first} is after {second}"
        out.append(ValidationResult(id=v.id, kind=v.kind, status=status, detail=detail))
    return out


def extract_case(
    case_id: str,
    docs: list[IngestedDocument],
    provider: LLMProvider,
    cfg: ExtractionConfig,
) -> CaseExtraction:
    extracted = [extract_document(d, provider, cfg) for d in docs]
    fields = merge(cfg.fieldset, extracted)
    return CaseExtraction(
        case_id=case_id,
        model=provider.model_name,
        model_digest=provider.model_digest(),
        prompt_version=cfg.prompt_version,
        fieldset_version=cfg.fieldset.fieldset_version,
        output_schema_version=cfg.output_schema_version,
        documents=extracted,
        fields=fields,
        validations=run_validations(cfg.fieldset, fields),
    )
