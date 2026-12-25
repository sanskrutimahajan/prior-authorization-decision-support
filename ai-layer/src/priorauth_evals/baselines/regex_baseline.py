"""Baseline (a): keyword/regex rules per criterion. No LLM, no retrieval, never abstains.

Thresholds come from the checklist params. It is deliberately naive about negation, family history,
dates and device channels; the gap to the full system shows what those components add.

Why it is kept next to regex_fields: this one predicts criterion verdicts on the v1.1 pack
(run_baseline and its committed results); regex_fields predicts field values on v1.2 (field_eval).
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Mapping

from priorauth.schemas.evidence import Verdict
from priorauth.schemas.policy import Checklist

INDEX = re.compile(r"\b(?:AHI|RDI|REI)\s*[:=]?\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
DATE = r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})"


def _parse_date(text: str) -> dt.date:
    if "/" in text:
        return dt.datetime.strptime(text, "%m/%d/%Y").date()
    return dt.date.fromisoformat(text)


def _keyword(term: str) -> str:
    term = term.removeprefix("history of ")
    return term[:-1] if term.endswith("disorders") else term


def predict(documents: Mapping[str, str], checklist: Checklist) -> dict[str, Verdict]:
    M, X = Verdict.MET, Verdict.MISSING
    text = "\n".join(documents[k] for k in sorted(documents))
    note = "\n".join(v for k, v in documents.items() if k.startswith("office_note"))
    out: dict[str, Verdict] = {}

    # CPAP-00: adult + OSA mentioned anywhere
    min_age = float(checklist.criterion("CPAP-00").params["min_age_years"])  # type: ignore[arg-type]
    dob = re.search(r"DOB:\s*" + DATE, text)
    study = re.search(r"Study date:\s*" + DATE, text)
    adult = bool(dob and study) and (
        (_parse_date(study.group(1)) - _parse_date(dob.group(1))).days / 365.25 >= min_age  # type: ignore[union-attr]
    )
    dx = re.search(r"obstructive sleep apnea|\bOSA\b", text, re.IGNORECASE)
    out["CPAP-00"] = M if adult and dx else X

    # CPAP-01: an office note mentions evaluation for sleep apnea (dates ignored)
    evaluated = re.search(r"\beval", note, re.IGNORECASE) and re.search(
        r"sleep apnea|\bOSA\b", note, re.IGNORECASE
    )
    out["CPAP-01"] = M if evaluated else X

    # CPAP-02: an order line and a supervising physician line
    ordered = re.search(r"ordered by", text, re.IGNORECASE)
    supervised = re.search(r"supervising physician", text, re.IGNORECASE)
    out["CPAP-02"] = M if ordered and supervised else X

    # CPAP-03: any qualifying test keyword (channel counts ignored)
    qualifying = re.search(r"polysomnograph|\bPSG\b|type\s*(?:ii|iii|iv)\b", text, re.IGNORECASE)
    out["CPAP-03"] = M if qualifying else X

    # CPAP-04 / CPAP-05: first index value in the text
    values = [float(v) for v in INDEX.findall(text)]
    p04 = checklist.criterion("CPAP-04").params
    p05 = checklist.criterion("CPAP-05").params
    first = values[0] if values else None
    out["CPAP-04"] = M if first is not None and first >= float(p04["min_index"]) else X  # type: ignore[arg-type]
    terms = [*p05["symptoms"], *p05["conditions"]]  # type: ignore[misc]
    support = any(re.search(re.escape(_keyword(t)), text, re.IGNORECASE) for t in terms)
    in_band = first is not None and float(p05["min_index"]) <= first <= float(p05["max_index"])  # type: ignore[arg-type]
    out["CPAP-05"] = M if in_band and support else X

    # CPAP-06: recorded time >= 2 h, or enough events for 2 h at the CPAP-04 threshold
    min_hours = float(checklist.criterion("CPAP-06").params["min_recorded_hours"])  # type: ignore[arg-type]
    hours = re.search(r"total (?:sleep|recording) time:\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    events = re.search(r"total apneas \+ hypopneas:\s*(\d+)", text, re.IGNORECASE)
    if hours and float(hours.group(1)) >= min_hours:
        out["CPAP-06"] = M
    elif hours and events:
        needed = float(p04["min_index"]) * min_hours  # type: ignore[arg-type]
        out["CPAP-06"] = M if int(events.group(1)) >= needed else X
    else:
        out["CPAP-06"] = X

    # CPAP-07: desaturation percentage stated and at least the required value
    min_desat = float(checklist.criterion("CPAP-07").params["min_desaturation_pct"])  # type: ignore[arg-type]
    desat = re.search(r"(\d+)%\s*(?:oxygen\s*)?desat", text, re.IGNORECASE)
    out["CPAP-07"] = M if desat and float(desat.group(1)) >= min_desat else X
    return out
