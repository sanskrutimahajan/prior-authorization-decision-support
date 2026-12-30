"""Evidence from a multi-document chart (PLAN.md Phase 3 Task 5): extract per document, then merge.

Per document (`extract_document`): the ingested pages are joined and redacted (`app/redaction.py`),
the lumbar prompt runs on the redacted text through `extract_evidence` (validators unchanged), the
original values are restored, and every quote is located on a page (`ground_quote`).

OCR pages (PLAN.md P-R1): the model often copies a misread line with the misreading corrected, so
its quote is not in the page text. `OcrQuoteSnapper` sits between the model and the validators: a
quote that is not in the document verbatim, but is within `OCR_QUOTE_MAX_ERROR_RATE` edits of a
unique place on an OCR-read page, is replaced by the page's own text before validation and flagged
`approximate`. Text-layer pages stay strictly verbatim. The validators still check the value
against the (page's own) quote.

Merging (`reconcile`), per field:
- flags and numbers: one value stated (in one or more documents) gives that value with every
  supporting quote; different values, or a CONFLICT inside a document, give null and a CONFLICT
  warning that lists each statement with its document and page, for the reviewer;
- diagnosis and treatment are names, not measurements: the first document (in chart order) that
  states them gives the value; scopeMatch is recomputed from them, as the validators do;
- warnings that explain a missing value (UNIT_MISMATCH, RANGE_STATED, MENTIONED_NO_VALUE) are kept
  only when no document gives a value; INJECTION_DETECTED is kept with its documents.
Every value is a suggestion for a reviewer to confirm.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.config import Settings
from app.extraction.scope import LUMBAR_ESI, Scope
from app.extraction.service import extract_evidence
from app.grounding.locate import GroundedQuote, ground_quote, locate
from app.ingest.pdf import IngestedDocument, PageText
from app.llm import ChatModel, LLMReply
from app.redaction import redact
from app.schemas.evidence import EVIDENCE_FIELDS, EvidenceExtraction, WarningCode
from app.schemas.extraction import ExtractResult

PAGE_BREAK = "\n\f\n"  # between pages in the text sent to the model; kept through redaction
TEXT_FIELDS = ("diagnosis", "treatment")
MISSING_VALUE_WARNINGS = ("UNIT_MISMATCH", "RANGE_STATED", "MENTIONED_NO_VALUE")

Value = bool | float | str | None


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourcedQuote(_Model):
    doc_id: str
    page: int | None  # None if the quote could not be placed on a page
    quote: str  # the original text, never a redaction placeholder
    approximate: bool = False  # matched by edit distance on an OCR page
    line: int | None = None  # line on the page where the quote starts (from 1)


class DocumentEvidence(_Model):
    doc_id: str
    doc_type: str
    result: ExtractResult  # values and quotes with the original (unredacted) text
    quotes: dict[str, SourcedQuote]  # field -> where its quote is, for fields with a value


class ChartField(_Model):
    value: Value
    quotes: list[SourcedQuote]


class ChartWarning(_Model):
    code: WarningCode
    field: str | None
    doc_ids: list[str]
    message: str


class ChartEvidence(_Model):
    fields: dict[str, ChartField]
    warnings: list[ChartWarning]
    needs_manual_entry: list[str]  # documents with no usable answer after the retry


class OcrQuoteSnapper:
    """Wraps the model: near-verbatim quotes on OCR pages become the page's own text (P-R1)."""

    def __init__(
        self, inner: ChatModel, document: str, pages: Sequence[PageText], max_error_rate: float
    ) -> None:
        self._inner = inner
        self._document = document
        self._ocr_pages = [p for p in pages if p.method == "ocr"]
        self._rate = max_error_rate
        self.approximate: set[str] = set()  # fields whose quote was snapped (last answer)

    @property
    def deployment(self) -> str:
        return self._inner.deployment

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        reply = self._inner.complete_json(messages, schema, schema_name)
        self.approximate = set()
        if not (self._ocr_pages and self._rate > 0 and reply.content):
            return reply
        try:
            raw = json.loads(reply.content)
        except json.JSONDecodeError:
            return reply  # the validators report it and the retry rule applies
        if not isinstance(raw, dict):
            return reply
        for name, item in raw.items():
            if not isinstance(item, dict) or not isinstance(item.get("quote"), str):
                continue
            quote = item["quote"]
            if not quote.strip() or locate(quote, self._document) is not None:
                continue
            found = ground_quote(quote, self._ocr_pages, self._rate)
            if isinstance(found, GroundedQuote):
                item["quote"] = found.text
                self.approximate.add(name)
        if not self.approximate:
            return reply
        return reply.model_copy(update={"content": json.dumps(raw)})


def _redacted_pages(pages: Sequence[PageText]) -> tuple[str, list[PageText], Any]:
    joined = PAGE_BREAK.join(p.text for p in pages)
    redaction = redact(joined)
    parts = redaction.text.split("\f")
    if len(parts) != len(pages):  # a page break inside a redacted span; never expected
        raise ValueError("page breaks did not survive redaction")
    parts = [part.removeprefix("\n").removesuffix("\n") for part in parts]
    out = [p.model_copy(update={"text": t}) for p, t in zip(pages, parts, strict=True)]
    return redaction.text, out, redaction


def extract_document(
    doc: IngestedDocument, model: ChatModel, settings: Settings, scope: Scope = LUMBAR_ESI
) -> DocumentEvidence:
    """Extract one ingested document (redacted for the model), with each quote's page and line.

    Quotes are mapped back to the original text by position: the quote is located in the
    redacted text and its offsets are translated through the redacted spans, so a stored quote is
    always a slice of the original document, never text with placeholders in it.
    """
    text, red_pages, redaction = _redacted_pages(doc.pages)
    original = PAGE_BREAK.join(p.text for p in doc.pages)
    snapper = OcrQuoteSnapper(model, text, red_pages, settings.ocr_quote_max_error_rate)
    redacted_result = extract_evidence(text, snapper, settings, scope)
    result = ExtractResult.model_validate_json(
        redaction.restore_json(redacted_result.model_dump_json())
    )
    quotes: dict[str, SourcedQuote] = {}
    if result.evidence is not None and redacted_result.evidence is not None:
        fixed: dict[str, Any] = {}
        for name in EVIDENCE_FIELDS:
            red_ev = getattr(redacted_result.evidence, name)
            ev = getattr(result.evidence, name)
            if red_ev.quote:
                span = locate(red_ev.quote, text)
                if span is None:  # the validators only keep quotes found in the text
                    raise ValueError(f"{doc.doc_id}: {name} quote is not in the redacted text")
                start, end = redaction.to_original(*span)
                ev = ev.model_copy(update={"quote": original[start:end]})
                fixed[name] = ev
            if ev.value is None or not ev.quote:
                continue
            found = ground_quote(ev.quote, doc.pages, settings.ocr_quote_max_error_rate)
            page, line = None, None
            if isinstance(found, GroundedQuote):
                page_text = next(p.text for p in doc.pages if p.page == found.page)
                page, line = found.page, page_text[: found.start].count("\n") + 1
            quotes[name] = SourcedQuote(
                doc_id=doc.doc_id,
                page=page,
                quote=ev.quote,
                approximate=name in snapper.approximate,
                line=line,
            )
        result = result.model_copy(update={"evidence": result.evidence.model_copy(update=fixed)})
    return DocumentEvidence(doc_id=doc.doc_id, doc_type=doc.doc_type, result=result, quotes=quotes)


def _same(a: Value, b: Value) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, int | float) and isinstance(b, int | float):
        return math.isclose(float(a), float(b), abs_tol=1e-9)
    return a == b


def _where(q: SourcedQuote) -> str:
    return f"{q.doc_id} p.{q.page}" if q.page else q.doc_id


def _scope_value(scope: Scope, diagnosis: Value, treatment: Value) -> bool | None:
    if diagnosis is None or treatment is None:
        return None
    return scope.matches_diagnosis(str(diagnosis)) and scope.matches_treatment(str(treatment))


def reconcile(docs: Sequence[DocumentEvidence], scope: Scope = LUMBAR_ESI) -> ChartEvidence:
    """Merge per-document evidence into one answer per field (rules in the module docstring)."""
    answered = [(d, d.result.evidence) for d in docs if d.result.evidence is not None]
    fields: dict[str, ChartField] = {}
    warnings: list[ChartWarning] = []
    for name in EVIDENCE_FIELDS:
        if name == "scopeMatch":
            continue
        stated: list[tuple[Value, SourcedQuote]] = []
        for d, ev in answered:
            value = getattr(ev, name).value
            if value is not None:
                quote = d.quotes.get(name) or SourcedQuote(
                    doc_id=d.doc_id, page=None, quote=getattr(ev, name).quote
                )
                stated.append((value, quote))
        inner_conflicts = [
            d.doc_id
            for d, ev in answered
            for w in ev.warnings
            if w.code == "CONFLICT" and w.field == name
        ]
        if name in TEXT_FIELDS:
            fields[name] = (
                ChartField(value=stated[0][0], quotes=[stated[0][1]])
                if stated
                else ChartField(value=None, quotes=[])
            )
            continue
        values = [v for v, _ in stated]
        disagree = any(not _same(values[0], v) for v in values[1:])
        if inner_conflicts or disagree:
            fields[name] = ChartField(value=None, quotes=[q for _, q in stated])
            listing = "; ".join(f"{v!r} ({_where(q)}): {q.quote}" for v, q in stated)
            doc_ids = sorted({q.doc_id for _, q in stated} | set(inner_conflicts))
            message = f"documents disagree: {listing}" if listing else "conflict within a document"
            warnings.append(
                ChartWarning(code="CONFLICT", field=name, doc_ids=doc_ids, message=message)
            )
        elif stated:
            fields[name] = ChartField(value=values[0], quotes=[q for _, q in stated])
        else:
            fields[name] = ChartField(value=None, quotes=[])
            for code in MISSING_VALUE_WARNINGS:
                ids = [
                    d.doc_id
                    for d, ev in answered
                    for w in ev.warnings
                    if (w.code, w.field) == (code, name)
                ]
                if ids:
                    message = f"{code} in {', '.join(ids)}"
                    warnings.append(
                        ChartWarning(code=code, field=name, doc_ids=ids, message=message)
                    )
    scope_value = _scope_value(scope, fields["diagnosis"].value, fields["treatment"].value)
    fields = {"scopeMatch": ChartField(value=scope_value, quotes=[]), **fields}
    if scope_value is False:
        warnings.append(
            ChartWarning(
                code="UNSUPPORTED_SCOPE",
                field="scopeMatch",
                doc_ids=[],
                message="diagnosis or treatment is outside the supported scope",
            )
        )
    elif scope_value is None:
        warnings.append(
            ChartWarning(
                code="SCOPE_UNDETERMINED",
                field="scopeMatch",
                doc_ids=[],
                message="diagnosis or treatment is not stated",
            )
        )
    injected = [
        d.doc_id for d, ev in answered if any(w.code == "INJECTION_DETECTED" for w in ev.warnings)
    ]
    if injected:
        warnings.append(
            ChartWarning(
                code="INJECTION_DETECTED",
                field=None,
                doc_ids=injected,
                message="instructions to the system were found and ignored",
            )
        )
    return ChartEvidence(
        fields={k: fields[k] for k in EVIDENCE_FIELDS},
        warnings=warnings,
        needs_manual_entry=[d.doc_id for d in docs if d.result.evidence is None],
    )


__all__ = [
    "ChartEvidence",
    "ChartField",
    "ChartWarning",
    "DocumentEvidence",
    "EvidenceExtraction",
    "OcrQuoteSnapper",
    "SourcedQuote",
    "extract_document",
    "reconcile",
]
