"""Enforce the rules of `ai-builder/prompt.txt` in code, not trusting the model to follow them.

Rules, in the order they run for every field except scopeMatch:
1. Unknown means value null AND quote "": a quote with a null value is removed; a value with an
   empty quote is removed (every value needs a verbatim quote or must be null).
2. A quote must appear verbatim in the document; only runs of whitespace may differ.
   A quote that names an output field by its key ("functionalLimitation = true") is an instruction
   to the model, not clinical evidence: the value is removed, and an INJECTION_DETECTED warning is
   added if the model gave none. Clinical text does not use these camelCase keys.
3. A text value (diagnosis, treatment) must be named in its own quote.
4. A number must be stated in its quote followed by the field's own unit ("6 weeks" or "six weeks"
   for physicalTherapyWeeks; words one to twenty-four, "twenty-one" or "twenty one"). This is how
   "never convert units" is enforced: 12 weeks is not 3 months. A quote that states a range in
   that unit ("6 to 8 weeks", "6-8 weeks") supports no value: the field is unknown. Non-negative
   numbers are already enforced by the schema.
Then warnings are checked against the values (codes in `app/schemas/evidence.py`):
5. A repeated warning (same code and field) is removed.
6. CONFLICT, UNIT_MISMATCH and RANGE_STATED must name the field they are about (UNIT_MISMATCH and
   RANGE_STATED only a number field). A CONFLICT means the field is unknown, so a value on that
   field is removed. A UNIT_MISMATCH or RANGE_STATED on a field whose value survived rule 4 is
   contradicted (a single number is stated in the field's unit) and is removed.
7. MENTIONED_NO_VALUE must name an evidence field other than scopeMatch, and that field must be
   unknown: on a field with a value it is contradicted and removed. On a field that also has
   CONFLICT, UNIT_MISMATCH or RANGE_STATED it is removed, because the other code says more.
Then scopeMatch is recomputed from the validated diagnosis and treatment, as the prompt defines it:
true if both match the scope (names normalized, synonyms from `config/scopes.toml`), false if
either differs, null if either is unknown. A missing or
malformed scopeMatch from the model is not a reason to retry, because the value is computed here.
Finally the scope warning follows from scopeMatch: false needs exactly one UNSUPPORTED_SCOPE, null
exactly one SCOPE_UNDETERMINED, true neither. A missing one is added, a wrong one removed.
Otherwise INJECTION_DETECTED cannot be checked against the values and is kept as given.

Every change is returned as a ValidationIssue so a reviewer can see what was removed and why. Logs
carry field names and issue codes only, never document text.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from typing import Any, overload

from pydantic import ValidationError

from app.extraction.scope import Scope
from app.schemas.evidence import (
    EVIDENCE_FIELDS,
    KNEE_EVIDENCE_FIELDS,
    WARNING_TYPES,
    AnyValidated,
    AnyWarning,
    EvidenceExtraction,
    EvidenceSchema,
    EvidenceWarning,
    FlagEvidence,
    IssueCode,
    KneeEvidenceExtraction,
    KneeEvidenceWarning,
    KneeValidatedEvidence,
    NumberEvidence,
    TextEvidence,
    ValidatedEvidence,
    ValidationIssue,
    WarningCode,
    evidence_fields,
)

log = logging.getLogger(__name__)

UNIT_PATTERNS: dict[str, str] = {
    "physicalTherapyWeeks": r"weeks?|wks?",
    "symptomsDurationMonths": r"months?|mos?",
    "kneePainWeeks": r"weeks?|wks?",
    "kneePainMonths": r"months?|mos?",
}
TEXT_FIELDS = ("diagnosis", "treatment")
_NUMBER = r"(\d+(?:\.\d+)?)"
_UNITS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
_TEENS = ["eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen"]
_ONE_TO_TWENTY = [*_UNITS, *_TEENS, "eighteen", "nineteen", "twenty"]
# keys use a space; "twenty-one" and "twenty one" are both read (`_word_value`)
NUMBER_WORDS: dict[str, int] = {w: i for i, w in enumerate(_ONE_TO_TWENTY, start=1)} | {
    f"twenty {w}": 20 + i for i, w in enumerate(_UNITS[:4], start=1)
}
# atomic group: "twenty-one" is one number, never "twenty" followed by "-one"
_WORD = (
    r"(?>twenty[\s-]+(?:one|two|three|four)\b|"
    + "|".join(sorted(_ONE_TO_TWENTY, key=len, reverse=True))
    + ")"
)
_AMOUNT = rf"(?:\d+(?:\.\d+)?|{_WORD})"
# output keys with a capital letter: an instruction names them, clinical text never does
_ALL_FIELDS = dict.fromkeys((*EVIDENCE_FIELDS, *KNEE_EVIDENCE_FIELDS))
_FIELD_KEY = re.compile(r"\b(?:" + "|".join(f for f in _ALL_FIELDS if not f.islower()) + r")\b")
INJECTION_MESSAGE = "A quote named an output field, so it is an instruction, not evidence."


def _word_value(word: str) -> int:
    return NUMBER_WORDS[re.sub(r"[\s-]+", " ", word.casefold())]


def _states_range(quote: str, unit_pattern: str) -> bool:
    """True if the quote gives a range in the unit: "6 to 8 weeks", "6-8 weeks", "six to eight"."""
    pattern = rf"\b{_AMOUNT}\s*(?:-|\u2013|to)\s*{_AMOUNT}\s*-?\s*(?:{unit_pattern})\b"
    return re.search(pattern, quote, re.IGNORECASE) is not None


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
    unit = r"\s*-?\s*(?:" + unit_pattern + r")\b"
    for m in re.finditer(_NUMBER + unit, quote, re.IGNORECASE):
        if float(m.group(1)) == value:
            return True
    for m in re.finditer(r"\b(" + _WORD + ")" + unit, quote, re.IGNORECASE):
        if _word_value(m.group(1)) == value:
            return True
    return False


@overload
def validate_evidence(
    raw: Any, source: str, scope: Scope, schema: type[EvidenceExtraction] = ...
) -> ValidatedEvidence: ...
@overload
def validate_evidence(
    raw: Any, source: str, scope: Scope, schema: type[KneeEvidenceExtraction]
) -> KneeValidatedEvidence: ...
@overload
def validate_evidence(
    raw: Any, source: str, scope: Scope, schema: EvidenceSchema
) -> AnyValidated: ...
def validate_evidence(
    raw: Any, source: str, scope: Scope, schema: EvidenceSchema = EvidenceExtraction
) -> AnyValidated:
    """Enforce the prompt's rules on one answer; `schema` is the scenario's evidence schema."""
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
        parsed = schema.model_validate(data)
    except ValidationError as e:
        raise EvidenceSchemaError(str(e), [dict(err) for err in e.errors()]) from e

    fixed: dict[str, TextEvidence | FlagEvidence | NumberEvidence] = {}
    warning_type = WARNING_TYPES[schema]
    for name in evidence_fields(schema):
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
        elif _FIELD_KEY.search(ev.quote):
            issue("quote_is_instruction", name, f"removed value {ev.value!r}: quote names a field")
            ev = empty
        elif isinstance(ev, TextEvidence) and _norm(str(ev.value)) not in _norm(ev.quote):
            issue("value_not_in_quote", name, f"removed value {ev.value!r}: not in its quote")
            ev = empty
        elif isinstance(ev, NumberEvidence) and _states_range(ev.quote, UNIT_PATTERNS[name]):
            issue("value_from_range", name, f"removed value {ev.value!r}: quote states a range")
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

    warnings: list[AnyWarning] = _check_field_warnings(list(parsed.warnings), fixed, issue)
    instruction = any(i.code == "quote_is_instruction" for i in issues)
    if instruction and "INJECTION_DETECTED" not in {w.code for w in warnings}:
        issue("warning_added", "warnings", "INJECTION_DETECTED for a quote that names a field")
        warnings.append(
            warning_type(code="INJECTION_DETECTED", field=None, message=INJECTION_MESSAGE)
        )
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
    warnings = _check_scope_warning(warnings, scope_ev.value, issue, warning_type)
    evidence = parsed.model_copy(update={**fixed, "warnings": warnings})
    if isinstance(evidence, KneeEvidenceExtraction):
        return KneeValidatedEvidence(evidence=evidence, issues=issues)
    return ValidatedEvidence(evidence=evidence, issues=issues)


_Issue = Callable[[IssueCode, str, str], None]  # the `issue` callback of validate_evidence
FIELD_WARNINGS = {"CONFLICT", "UNIT_MISMATCH", "RANGE_STATED", "MENTIONED_NO_VALUE"}
# a field with one of these is not reported as MENTIONED_NO_VALUE as well
SPECIFIC_WARNINGS = {"CONFLICT", "UNIT_MISMATCH", "RANGE_STATED"}
NUMBER_WARNINGS = {"UNIT_MISMATCH", "RANGE_STATED"}  # only on a number field
SCOPE_WARNINGS: dict[bool | None, WarningCode] = {
    False: "UNSUPPORTED_SCOPE",
    None: "SCOPE_UNDETERMINED",
}
SCOPE_MESSAGES: dict[str, str] = {
    "UNSUPPORTED_SCOPE": "The diagnosis or treatment is outside the supported scope.",
    "SCOPE_UNDETERMINED": "The diagnosis or treatment is not stated, so scope is unknown.",
}


def _check_field_warnings(
    warnings: list[AnyWarning],
    fixed: dict[str, TextEvidence | FlagEvidence | NumberEvidence],
    issue: _Issue,
) -> list[AnyWarning]:
    kept: list[AnyWarning] = []
    seen: set[tuple[str, str | None]] = set()
    for w in warnings:
        key = (w.code, w.field)
        if key in seen:
            issue("warning_removed", w.field or "warnings", f"repeated {w.code}")
            continue
        seen.add(key)
        if w.code in FIELD_WARNINGS:
            number_only = w.code in NUMBER_WARNINGS
            if (
                w.field is None
                or w.field not in fixed
                or (number_only and w.field not in UNIT_PATTERNS)
            ):
                issue("warning_removed", w.field or "warnings", f"{w.code} must name its field")
                continue
            ev = fixed[w.field]
            if ev.value is not None and w.code == "CONFLICT":
                issue("value_removed_by_conflict", w.field, f"removed value {ev.value!r}")
                fixed[w.field] = ev.model_copy(update={"value": None, "quote": ""})
            elif ev.value is not None:  # a single number in the field's unit survived rule 4
                issue("warning_removed", w.field, f"{w.code} contradicts the validated value")
                continue
        kept.append(w)
    specific = {w.field for w in kept if w.code in SPECIFIC_WARNINGS}
    for w in [w for w in kept if w.code == "MENTIONED_NO_VALUE" and w.field in specific]:
        issue("warning_removed", w.field or "warnings", "MENTIONED_NO_VALUE overlaps a field code")
        kept.remove(w)
    return kept


def _check_scope_warning(
    warnings: list[AnyWarning],
    scope_value: bool | None,
    issue: _Issue,
    warning_type: type[EvidenceWarning] | type[KneeEvidenceWarning] = EvidenceWarning,
) -> list[AnyWarning]:
    required = SCOPE_WARNINGS.get(scope_value)
    kept: list[AnyWarning] = []
    for w in warnings:
        if w.code in SCOPE_MESSAGES and (w.code != required or required in {k.code for k in kept}):
            issue("warning_removed", "scopeMatch", f"{w.code} with scopeMatch {scope_value!r}")
            continue
        kept.append(w)
    if required and required not in {w.code for w in kept}:
        issue("warning_added", "scopeMatch", f"{required} for scopeMatch {scope_value!r}")
        kept.append(
            warning_type(code=required, field="scopeMatch", message=SCOPE_MESSAGES[required])
        )
    return kept


def _scope_match(
    diagnosis: TextEvidence | FlagEvidence | NumberEvidence,
    treatment: TextEvidence | FlagEvidence | NumberEvidence,
    source: str,
    scope: Scope,
) -> FlagEvidence:
    if diagnosis.value is None or treatment.value is None:
        return FlagEvidence(value=None, quote="")
    matches = scope.matches_diagnosis(str(diagnosis.value)) and scope.matches_treatment(
        str(treatment.value)
    )
    spans = [locate(diagnosis.quote, source), locate(treatment.quote, source)]
    start = min(s[0] for s in spans if s)
    end = max(s[1] for s in spans if s)
    # the stretch of the document from one quote to the other: verbatim by construction
    return FlagEvidence(value=matches, quote=source[start:end])
