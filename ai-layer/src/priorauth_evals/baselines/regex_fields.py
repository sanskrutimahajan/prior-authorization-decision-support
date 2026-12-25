"""Regex/rules field baseline for the CPAP pack (harness only, CPAP-specific on purpose).

Reads the same ingested page text as the LLM (text layer or OCR) and answers in the same output
schema, so its answers pass through the same grounding, normalization and quote checks
(`priorauth.extraction.extract.validate_output`). Label patterns take the first match; findings use
the pack's synonym lists with a "denies" rule for negation and a relative-words rule for family
history. Three pattern bugs were fixed after its first dev run (index captured its label, the
desaturation pattern crossed line breaks, sentences split at line wraps), and the desaturation fix
was then loosened so a wrapped "oxygen / desaturation" still matches; no other tuning.
The patterns were written by the author of the synthetic document templates, so on this
data the baseline is strong; real documents would be harder for it.

Usage:
  uv run python -m priorauth_evals.baselines.regex_fields --pack medicare/dme-mac/cpap/v1.2 \\
      --split dev [--run-id dev-regex-fields-v1]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.extraction.extract import merge, run_validations, validate_output
from priorauth.extraction.schema import (
    FindingItemOut,
    FindingsOut,
    ScalarOut,
    fields_for,
    output_model,
)
from priorauth.ingest.pdf import IngestedDocument
from priorauth.ingest.tesseract import TesseractOcr
from priorauth.policy.fields import load_fieldset
from priorauth.schemas.extraction import CaseExtraction, DocumentExtraction
from priorauth.schemas.fields import FieldDef, FieldSet
from priorauth_evals.ingested import ingest_case

SYSTEM = "regex-fields-v1"
DATE = (
    r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}-[A-Za-z]{3}-\d{4}"
    r"|[A-Z][a-z]+ \d{1,2}, \d{4})"
)
NAME = r"((?:Dr\.?\s+)?[A-Z][a-z]+(?:\s+[A-Z][a-z'-]+)+)"
NUM = r"(\d+(?:\.\d+)?)"
INDEX_UNIT = r"(?:\s*(?:events/hour|events per hour|ev/hr|/hr|/h|per hour))?"

# field -> list of (pattern, group holding the value); first match on any page wins
SCALAR_PATTERNS: dict[str, list[tuple[str, int]]] = {
    "birth_date": [(r"DOB:?\s*" + DATE, 1)],
    "sleep_test_date": [
        (r"(?:Study date|Date of study|Recording date)\s*:\s*" + DATE, 1),
        (r"(?:sleep study|sleep test) from\s+" + DATE, 1),
    ],
    "evaluation_visit_date": [(r"(?:Date of service|Visit date|DOS)\s*:\s*" + DATE, 1)],
    "test_ordering_physician": [(r"(?:Ordered by|Ordering provider)\s*:\s*" + NAME, 1)],
    "test_supervising_physician": [
        (r"(?:supervising physician|supervised by)\s*:\s*" + NAME, 1),
        (r"Electronically signed:\s*" + NAME, 1),
    ],
    "sleep_test_channels": [(r"\b(\d{1,2})\s*(?:channels|ch)\b", 1)],
    "respiratory_event_index": [
        (r"\b(?:AHI|RDI)\)?\s*(?:of|:|=)?\s*(\d+(?:\.\d+)?" + INDEX_UNIT + ")", 1),
    ],
    "respiratory_event_index_type": [(r"\b(AHI|RDI)\b", 1)],
    "recording_hours": [
        (
            r"Total (?:recording|sleep) time\s*(?::|was)?\s*"
            r"(\d+(?:\.\d+)?\s*(?:hours|hrs|h|minutes|min))\b",
            1,
        )
    ],
    "respiratory_event_count": [
        (r"(?:Total apneas \+ hypopneas|Apneas \+ hypopneas)\s*:?\s*(\d+)", 1),
        (r"(\d+) apneas and hypopneas", 1),
    ],
    "hypopnea_airflow_reduction_pct": [
        (r"(\d+)%\s*(?:reduction|drop|or greater airflow|airflow drop)", 1)
    ],
    "hypopnea_min_duration_seconds": [(r"hypopnea.*?(\d+)\s*(?:seconds|s)\b", 1)],
    "hypopnea_desaturation_pct": [
        (r"(\d+)%[ \t]*(?:oxygen\s+)?desat", 1),  # no line break right after the percent
        (r"desaturation of\s*(\d+)%", 1),
    ],
}
TEST_TYPES = [
    (r"polysomnograph|\bPSG\b", "attended_psg_lab"),
    (r"type\s+IV\b", "hst_type_iv"),
    (r"type\s+III\b", "hst_type_iii"),
    (r"type\s+II\b", "hst_type_ii"),
    (r"oximetry", "home_pulse_oximetry"),
    (r"home sleep test", "home_test_unspecified_type"),
]


def _scalar(doc: IngestedDocument, patterns: list[tuple[str, int]]) -> ScalarOut:
    for pattern, group in patterns:
        for p in doc.pages:
            m = re.search(
                pattern,
                p.text,
                re.IGNORECASE | re.DOTALL if "hypopnea.*" in pattern else re.IGNORECASE,
            )
            if m:
                quote = m.group(0)
                if "\n" in quote and "hypopnea.*" in pattern:  # keep the duration phrase only
                    quote = quote.splitlines()[-1]
                return ScalarOut(found=True, value=m.group(group), page=p.page, quote=quote)
    return ScalarOut(found=False, value="", page=0, quote="")


def _line_at(text: str, start: int) -> str:
    a = text.rfind("\n", 0, start) + 1
    b = text.find("\n", start)
    return text[a : b if b >= 0 else len(text)]


def _test_type(doc: IngestedDocument) -> ScalarOut:
    for p in doc.pages:
        m = re.search(
            r"(?:Study type|Test performed|Procedure)\s*:\s*[^\n]+", p.text, re.IGNORECASE
        )
        if not m:
            continue
        line = m.group(0)
        for pattern, category in TEST_TYPES:
            if re.search(pattern, line, re.IGNORECASE):
                return ScalarOut(found=True, value=category, page=p.page, quote=line)
    return ScalarOut(found=False, value="", page=0, quote="")


def _diagnosis(doc: IngestedDocument) -> ScalarOut:
    for p in doc.pages:
        m = re.search(
            r"(?:No obstructive sleep apnea|did not show obstructive sleep apnea)", p.text, re.I
        )
        if m:
            return ScalarOut(found=True, value="absent", page=p.page, quote=m.group(0))
    for p in doc.pages:
        for pat in (
            r"(?:Impression|Imp|Assessment)\s*:\s*[^\n]*?(?:obstructive sleep apnea|\bOSA\b)",
            r"Obstructive sleep apnea \(G47\.33\)",
        ):
            m = re.search(pat, p.text, re.IGNORECASE)
            if m and not re.search(r"suspected|forwarded", m.group(0), re.IGNORECASE):
                return ScalarOut(found=True, value="present", page=p.page, quote=m.group(0))
    return ScalarOut(found=False, value="", page=0, quote="")


def _sentence_at(text: str, start: int, end: int) -> str:
    a = max(text.rfind(".", 0, start), text.rfind("\n\n", 0, start)) + 1
    b = min(i for i in (text.find(".", end), text.find("\n\n", end), len(text)) if i >= 0)
    return text[a:b].strip()


def _findings(doc: IngestedDocument, f: FieldDef) -> FindingsOut:
    items: list[FindingItemOut] = []
    family_words = r"family|fhx|father|mother|brother|sister"
    for item, synonyms in f.categories.items():
        terms = sorted([item, *synonyms], key=len, reverse=True)
        pattern = r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")"
        for p in doc.pages:
            m = re.search(pattern, p.text, re.IGNORECASE)
            if not m:
                continue
            sentence = _sentence_at(p.text, m.start(), m.end())
            line = _line_at(p.text, m.start())
            if "negated" in {a.value for a in f.assertions} and re.search(
                r"\bden(y|ies|ied)\b", sentence, re.I
            ):
                assertion = "negated"
            elif "family" in {a.value for a in f.assertions} and re.search(
                family_words, line, re.I
            ):
                assertion = "family"
            else:
                assertion = "present"
            items.append(
                FindingItemOut(item=item, assertion=assertion, page=p.page, quote=sentence or line)
            )
            break
    return FindingsOut(items=items)


def answer(doc: IngestedDocument, fields: list[FieldDef]) -> BaseModel:
    special: dict[str, Callable[[IngestedDocument], ScalarOut]] = {
        "sleep_test_type": _test_type,
        "osa_diagnosis": _diagnosis,
    }
    out: dict[str, Any] = {}
    for f in fields:
        if f.id in special:
            out[f.id] = special[f.id](doc)
        elif f.categories and f.assertions:
            out[f.id] = _findings(doc, f)
        else:
            out[f.id] = _scalar(doc, SCALAR_PATTERNS.get(f.id, []))
    return output_model(fields).model_validate({k: v.model_dump() for k, v in out.items()})


def run_case(
    case_id: str,
    docs: list[IngestedDocument],
    fieldset: FieldSet,
    pivot: int,
    ocr_max_error_rate: float = 0.0,
) -> CaseExtraction:
    extracted = []
    for d in docs:
        fields = fields_for(fieldset, d.doc_type)
        extracted.append(
            DocumentExtraction(
                doc_id=d.doc_id,
                doc_type=d.doc_type,
                fields_requested=[f.id for f in fields],
                values=(
                    validate_output(d, fields, answer(d, fields), pivot, ocr_max_error_rate)
                    if fields
                    else []
                ),
                model_output_valid=True,
                attempts=0,
            )
        )
    merged = merge(fieldset, extracted)
    return CaseExtraction(
        case_id=case_id,
        model=SYSTEM,
        model_digest="n/a",
        prompt_version="n/a",
        fieldset_version=fieldset.fieldset_version,
        documents=extracted,
        fields=merged,
        validations=run_validations(fieldset, merged),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--milestone")
    ap.add_argument("--run-id")
    args = ap.parse_args()
    if args.split == "test" and not args.milestone:
        raise SystemExit("test split is scored once per milestone: pass --milestone")
    settings = load_settings()
    pack_dir = settings.pack_dir(args.pack)
    data = pack_dir / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    fieldset = load_fieldset(pack_dir / "extraction" / "fields.yaml")
    ocr = TesseractOcr(settings.ingest)
    run_id = args.run_id or f"{args.split}-{SYSTEM}"
    out_dir = PROJECT_ROOT / settings.paths.runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    unreadable: dict[str, str] = {}
    for cid in split[args.split]:
        ingested = ingest_case(
            data / "cases" / cid,
            settings.ingest,
            ocr,
            PROJECT_ROOT / settings.paths.ingest_cache_dir,
        )
        unreadable |= ingested.unreadable
        result = run_case(
            cid,
            list(ingested.documents.values()),
            fieldset,
            settings.extraction.two_digit_year_pivot,
            settings.extraction.ocr_quote_max_error_rate,
        )
        (out_dir / f"{cid}.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
    meta = {
        "run_id": run_id,
        "date": dt.date.today().isoformat(),
        "pack": args.pack,
        "dataset_version": split["dataset_version"],
        "split": args.split,
        "milestone": args.milestone,
        "cases": split[args.split],
        "model": SYSTEM,
        "model_digest": "n/a",
        "prompt_version": "n/a",
        "ocr_quote_max_error_rate": settings.extraction.ocr_quote_max_error_rate,
        "fieldset_version": fieldset.fieldset_version,
        "ocr_engine": ocr.name,
        "documents_unreadable": unreadable,
    }
    (out_dir / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_dir.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
