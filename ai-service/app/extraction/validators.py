"""Enforce the rules of `ai/prompt.txt` in code instead of trusting the model to follow them.

Rules, in the order they run for every field except scopeMatch:
1. Unknown means value null AND quote "": a quote with a null value is removed; a value with an
   empty quote is removed (every value needs a verbatim quote or must be null).
2. A quote must appear verbatim in the document; only runs of whitespace may differ.
3. A text value (diagnosis, treatment) must be named in its own quote.
4. A number must be stated in its quote followed by the field's own unit ("6 weeks" for
   physicalTherapyWeeks). This is how "never convert units" is enforced: 12 weeks is not 3 months.
   Non-negative numbers are already enforced by the schema.
Then scopeMatch is recomputed from the validated diagnosis and treatment, as the prompt defines it:
true if both match the scope, false if either differs, null if either is unknown. A missing or
malformed scopeMatch from the model is not a reason to retry, because the value is computed here.

Every change is returned as a ValidationIssue so a reviewer can see what was removed and why. Logs
carry field names and issue codes only, never document text.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from pydantic import ValidationError

from app.extraction.scope import Scope
from app.schemas.evidence import (
    EVIDENCE_FIELDS,
    EvidenceExtraction,
    FlagEvidence,
    IssueCode,
    NumberEvidence,
    TextEvidence,
    ValidatedEvidence,
    ValidationIssue,
)

log = logging.getLogger(__name__)

UNIT_PATTERNS: dict[str, str] = {
    "physicalTherapyWeeks": r"weeks?|wks?",
    "symptomsDurationMonths": r"months?|mos?",
}
TEXT_FIELDS = ("diagnosis", "treatment")
_NUMBER = r"(\d+(?:\.\d+)?)"


class EvidenceSchemaError(ValueError):
    """The model output does not have the prompt's shape or types (input for the retry rule)."""

    def __init__(self, message: str, errors: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []


def locate(quote: str, source: str) -> tuple[int, int] | None:
    """Start and end of `quote` in `source`, letting any run of whitespace match any other."""
    tokens = quote.split()
    if not tokens:
        return None
    m = re.search(r"\s+".join(re.escape(t) for t in tokens), source)
    return (m.start(), m.end()) if m else None


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold().strip(" .,;:")


def _number_in_quote(value: float, quote: str, unit_pattern: str) -> bool:
    for m in re.finditer(_NUMBER + r"\s*-?\s*(?:" + unit_pattern + r")\b", quote, re.IGNORECASE):
        if float(m.group(1)) == value:
            return True
    return False


def validate_evidence(raw: Any, source: str, scope: Scope) -> ValidatedEvidence:
    if not isinstance(raw, dict):
        raise EvidenceSchemaError("model output is not a JSON object")
    issues: list[ValidationIssue] = []

    def issue(code: IssueCode, field: str, detail: str) -> None:
        issues.append(ValidationIssue(code=code, field=field, detail=detail))
        log.warning("evidence validation: %s on %s", code, field)

    data = dict(raw)
    model_scope: FlagEvidence | None = None
    try:
        model_scope = FlagEvidence.model_validate(data.get("scopeMatch"))
    except ValidationError:
        issue("scope_match_malformed", "scopeMatch", f"model returned {data.get('scopeMatch')!r}")
    data["scopeMatch"] = {"value": None, "quote": ""}  # recomputed below
    try:
        parsed = EvidenceExtraction.model_validate(data)
    except ValidationError as e:
        raise EvidenceSchemaError(str(e), [dict(err) for err in e.errors()]) from e

    fixed: dict[str, TextEvidence | FlagEvidence | NumberEvidence] = {}
    for name in EVIDENCE_FIELDS:
        if name == "scopeMatch":
            continue
        ev: TextEvidence | FlagEvidence | NumberEvidence = getattr(parsed, name)
        empty = ev.model_copy(update={"value": None, "quote": ""})
        if ev.value is None:
            if ev.quote:
                issue("quote_without_value", name, f"removed quote: {ev.quote!r}")
                ev = empty
        elif not ev.quote:
            issue("value_without_quote", name, f"removed value {ev.value!r}: no quote")
            ev = empty
        elif locate(ev.quote, source) is None:
            issue("quote_not_in_source", name, f"removed value {ev.value!r}: quote not found")
            ev = empty
        elif isinstance(ev, TextEvidence) and _norm(str(ev.value)) not in _norm(ev.quote):
            issue("value_not_in_quote", name, f"removed value {ev.value!r}: not in its quote")
            ev = empty
        elif (
            isinstance(ev, NumberEvidence)
            and ev.value is not None
            and not _number_in_quote(ev.value, ev.quote, UNIT_PATTERNS[name])
        ):
            issue(
                "number_not_supported_by_quote",
                name,
                f"removed value {ev.value!r}: quote does not state it in the field's unit",
            )
            ev = empty
        fixed[name] = ev

    scope_ev = _scope_match(fixed["diagnosis"], fixed["treatment"], source, scope)
    if model_scope is not None and model_scope.value != scope_ev.value:
        issue(
            "scope_match_corrected",
            "scopeMatch",
            f"model said {model_scope.value!r}, recomputed {scope_ev.value!r}",
        )
    if (
        model_scope is not None
        and model_scope.value == scope_ev.value
        and model_scope.value is not None
        and locate(model_scope.quote, source) is not None
    ):
        scope_ev = model_scope  # same answer, and the model's quote is verbatim: keep it
    fixed["scopeMatch"] = scope_ev
    return ValidatedEvidence(evidence=parsed.model_copy(update=fixed), issues=issues)


def _scope_match(
    diagnosis: TextEvidence | FlagEvidence | NumberEvidence,
    treatment: TextEvidence | FlagEvidence | NumberEvidence,
    source: str,
    scope: Scope,
) -> FlagEvidence:
    if diagnosis.value is None or treatment.value is None:
        return FlagEvidence(value=None, quote="")
    matches = _norm(str(diagnosis.value)) == _norm(scope.diagnosis) and _norm(
        str(treatment.value)
    ) == _norm(scope.treatment)
    spans = [locate(diagnosis.quote, source), locate(treatment.quote, source)]
    start = min(s[0] for s in spans if s)
    end = max(s[1] for s in spans if s)
    # the stretch of the document from one quote to the other: verbatim by construction
    return FlagEvidence(value=matches, quote=source[start:end])
