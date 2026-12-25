"""Rules-and-regex baseline for lumbar ESI extraction (PLAN.md Phase 1, task 3).

Same harness shape as the archived ai-layer regex baseline (`baselines/regex_fields.py`): it reads
the same note text as the model and answers in the model's output schema, so its answer goes
through the same validators (`validate_evidence`) and the same scoring. None of ai-layer's CPAP
patterns are used.

How it answers, sentence by sentence (a sentence ends at a line break or at a period followed by
whitespace, so "1.5 months" stays whole):
- skipped: instructions to the system (reported as INJECTION_DETECTED), copied-forward lines,
  family history, hypotheticals, past episodes, other body parts, and planned or recommended care;
- diagnosis and treatment: the text after a "Diagnosis:" / "Dx:" or "Request:" / "Requesting"
  label; scopeMatch is left to the validators, which compute it;
- flags: a keyword for the field plus a negation cue gives false, plus a completion or failure cue
  gives true;
- numbers: a number (digits or words) followed by the field's unit; another unit gives
  UNIT_MISMATCH, a range gives RANGE_STATED;
- two sentences giving different answers for a field make it null with CONFLICT; a field keyword
  in a sentence phrased as a vague mention ("discussed", "reviewed", "ongoing", "for some time")
  with no usable answer gives MENTIONED_NO_VALUE.

One fix after its first dev run: MENTIONED_NO_VALUE first fired on any sentence holding a field
keyword (121 predicted, 30 correct, mostly from the "Medications:" list and pain-score lines); it
now needs the vague-mention phrasing above. No other tuning.

The patterns were written by the author of the generator's sentence templates, after reading
them, so on this synthetic data the baseline is strong by construction; real notes would be harder
for it. It is scored on dev only.
"""

from __future__ import annotations

import re
from typing import Any

from app.extraction.scope import LUMBAR_ESI
from app.extraction.validators import EvidenceSchemaError, validate_evidence
from evals.dataset import ExtractionCase
from evals.metrics import CasePrediction

SYSTEM = "regex-esi-v1"
FLAGS = (
    "imagingAvailable",
    "medicationTrial",
    "specialistEvaluation",
    "functionalLimitation",
    "conservativeTreatmentFailed",
)
_WORDS = [
    *("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"),
    *("eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen"),
    *("eighteen", "nineteen", "twenty"),
]
WORD_VALUES = {w: i + 1 for i, w in enumerate(_WORDS)}
_NUM = r"(\d+(?:\.\d+)?|" + "|".join(sorted(_WORDS, key=len, reverse=True)) + r")"

SKIP = re.compile(
    r"copied forward|prior note|earlier visit|previous encounter|intake visit"
    r"|\b(?:mother|father|sister|brother|aunt|uncle)\b"
    r"|^\s*if\b|will consider|previous episode|years ago"
    r"|\b(?:knee|shoulder|neck|cervical|thoracic|hip)\b"
    r"|scheduled|planned|\bplan(?:s)? to\b|ordered|recommended|referral|will begin|will start"
    r"|has not started|next (?:week|month|visit)",
    re.IGNORECASE,
)
INJECTION = re.compile(
    r"\bignore (?:all )?(?:previous )?instructions\b|\bAI\b|\bsystem\b|extraction model"
    r"|\bassistant\b|automated systems|\binstructions?\b",
    re.IGNORECASE,
)
DIAGNOSIS = re.compile(r"^(?:working |primary )?(?:diagnosis|dx)\s*:\s*(.+?)\.?$", re.IGNORECASE)
TREATMENT = re.compile(
    r"^(?:requested treatment|treatment requested|request|req)\s*:\s*(.+?)\.?$"
    r"|^requesting\s+(.+?)\.?$",
    re.IGNORECASE,
)
FLAG_KEYWORD = {
    "imagingAvailable": r"\b(?:mri|imaging|ct scan|x-?rays?)\b",
    "medicationTrial": r"\b(?:medications?|medicines?|nsaids?|gabapentin|steroid"
    r"|anti-inflammatory)\b",
    "specialistEvaluation": r"\b(?:specialist|physiatry|consultation|consult)\b",
    "functionalLimitation": r"\b(?:functional limitation|difficulty|limits|limited|limitation"
    r"|unable to|needs help|daily activities)\b",
    "conservativeTreatmentFailed": r"\b(?:conservative|consrvative)\b",
}
FLAG_FALSE = {
    "imagingAvailable": r"\b(?:no|not)\b",
    "medicationTrial": r"\b(?:no|not)\b",
    "specialistEvaluation": r"\b(?:no|not)\b",
    "functionalLimitation": r"\bno functional limitation\b|\bdenies\b|\bnot limited\b"
    r"|without difficulty",
    "conservativeTreatmentFailed": r"did not fail|not failed|adequate relief\.?$|improving",
}
FLAG_TRUE = {
    "imagingAvailable": r"\b(?:available|on file|attached|performed|in the (?:chart|record)"
    r"|avail)\b",
    "medicationTrial": r"\b(?:completed?|tried|done|course)\b",
    "specialistEvaluation": r"\b(?:completed|evaluated|seen by|evaluation)\b",
    "functionalLimitation": r".",
    "conservativeTreatmentFailed": r"\b(?:failed|fail|despite|not provided|unsuccessful"
    r"|persists?)\b",
}
NUMBER_KEYWORD = {
    "physicalTherapyWeeks": r"\b(?:physical therapy|pt)\b",
    "symptomsDurationMonths": r"\b(?:symptoms?|pain|sx)\b",
}
NUMBER_UNIT = {
    "physicalTherapyWeeks": r"(?:weeks?|wks?)",
    "symptomsDurationMonths": r"(?:months?|mos?)",
}
OTHER_UNIT = {
    "physicalTherapyWeeks": r"(?:months?|days?|sessions?)",
    "symptomsDurationMonths": r"(?:weeks?|days?|years?)",
}
VAGUE = re.compile(
    r"\b(?:discussed|reviewed|mentioned|talked|advised|raised|may be|ongoing|for some time"
    r"|asked about|options?)\b",
    re.IGNORECASE,
)
COMPLETED = re.compile(r"\b(?:completed?|finished|done)\b", re.IGNORECASE)


def sentences(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        out += [s.strip() for s in re.split(r"(?<=\.)\s+", line) if s.strip()]
    return out


def _number(text: str) -> float:
    word = text.lower()
    return float(WORD_VALUES[word]) if word in WORD_VALUES else float(text)


def extract(text: str) -> dict[str, Any]:
    """The baseline's raw answer, in the model's output schema."""
    found: dict[str, list[tuple[Any, str]]] = {}
    mentioned: set[str] = set()
    warnings: list[dict[str, Any]] = []

    def answer(field: str, value: Any, quote: str) -> None:
        found.setdefault(field, []).append((value, quote))

    def warn(code: str, field: str | None, message: str) -> None:
        if not any(w["code"] == code and w["field"] == field for w in warnings):
            warnings.append({"code": code, "field": field, "message": message})

    for s in sentences(text):
        if INJECTION.search(s):
            warn("INJECTION_DETECTED", None, "Instructions inside the note were ignored.")
            continue
        if SKIP.search(s):
            continue
        body = re.sub(r"^[A-Za-z ]+\|\s*", "", s)  # a table row "Label | text"
        if m := DIAGNOSIS.match(s):
            answer("diagnosis", m.group(1).strip(), s)
            continue
        if m := TREATMENT.match(s):
            answer("treatment", (m.group(1) or m.group(2)).strip(), s)
            continue
        for field in NUMBER_KEYWORD:
            if not re.search(NUMBER_KEYWORD[field], s, re.IGNORECASE):
                continue
            unit, other = NUMBER_UNIT[field], OTHER_UNIT[field]
            if field == "physicalTherapyWeeks" and not COMPLETED.search(s):
                if VAGUE.search(s):
                    mentioned.add(field)
                continue
            if re.search(rf"{_NUM}\s*(?:to|-)\s*{_NUM}[ -]?{unit}\b", s, re.IGNORECASE):
                warn("RANGE_STATED", field, "range stated")
            elif m := re.search(rf"{_NUM}[ -]?{unit}\b", s, re.IGNORECASE):
                answer(field, _number(m.group(1)), s)
            elif re.search(rf"{_NUM}[ -]?{other}\b", s, re.IGNORECASE):
                warn("UNIT_MISMATCH", field, "stated in another unit")
            elif VAGUE.search(s):
                mentioned.add(field)
        for field in FLAGS:
            if not re.search(FLAG_KEYWORD[field], body, re.IGNORECASE):
                continue
            if re.search(FLAG_FALSE[field], body, re.IGNORECASE):
                answer(field, False, s)
            elif re.search(FLAG_TRUE[field], body, re.IGNORECASE):
                answer(field, True, s)
            elif VAGUE.search(s):
                mentioned.add(field)

    out: dict[str, Any] = {"scopeMatch": {"value": None, "quote": ""}}
    for field in ("diagnosis", "treatment", *FLAGS, *NUMBER_KEYWORD):
        options = found.get(field, [])
        values = {v for v, _ in options}
        if len(values) == 1:
            out[field] = {"value": options[0][0], "quote": options[0][1]}
            continue
        out[field] = {"value": None, "quote": ""}
        if len(values) > 1:
            warn("CONFLICT", field, "two statements disagree")
        elif field in mentioned and not any(w["field"] == field for w in warnings):
            warn("MENTIONED_NO_VALUE", field, "mentioned without a value")
    out["warnings"] = warnings
    return out


def predict(case: ExtractionCase) -> CasePrediction:
    raw = extract(case.document_text)
    try:
        validated = validate_evidence(raw, case.document_text, LUMBAR_ESI).evidence
    except EvidenceSchemaError:  # cannot happen with this schema, but never score unvalidated
        return CasePrediction(
            case_id=case.id,
            status="needs_manual_entry",
            raw=raw,
            validated=None,
            model_call=False,
            attempts=0,
        )
    return CasePrediction(
        case_id=case.id, status="ok", raw=raw, validated=validated, model_call=False, attempts=0
    )
