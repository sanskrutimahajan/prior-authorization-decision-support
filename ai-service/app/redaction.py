"""PHI redaction before any LLM call (PLAN.md Phase 3): Presidio analyzer and anonymizer.

Entities found are replaced with numbered placeholders (`<PERSON_1>`, `<MRN_1>`; the same value
gets the same placeholder), so the model still sees that a name or ID was there. The mapping from
placeholder back to the original lives only in the returned `Redaction` object, in memory, for the
request; it is never logged, cached or stored.

Recognizers: Presidio's spaCy NER for PERSON (model `en_core_web_lg`) and its predefined phone,
email and SSN recognizers, plus custom patterns for the formats in the synthetic data: MRN
(`A` and 7 digits), member ID (`ZXK` and 9 digits), dates of birth (mm/dd/yyyy) and 7-digit
local phone numbers. Presidio's generic DATE_TIME is not used: it matches durations such as
"6 weeks", which are the evidence. All data here is synthetic.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer import RecognizerResult as Found
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import (
    ConflictResolutionStrategy,
    OperatorConfig,
    RecognizerResult,
)

SPACY_MODEL = "en_core_web_lg"
ENTITIES = (
    "PERSON",
    "DATE_OF_BIRTH",
    "MRN",
    "MEMBER_ID",
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "US_SSN",
)
SCORE_THRESHOLD = 0.4
IGNORED_NER_LABELS = (
    "CARDINAL", "DATE", "EVENT", "FAC", "GPE", "LANGUAGE", "LAW", "LOC", "MONEY", "NORP",
    "ORDINAL", "ORG", "PERCENT", "PRODUCT", "QUANTITY", "TIME", "WORK_OF_ART",
)  # fmt: skip

# Medical eponyms spaCy may tag as people (reflexes, signs, tests); never redacted as PERSON
EPONYMS = frozenset(
    {"Achilles", "Babinski", "Hoffmann", "Lasegue", "Spurling", "Patrick", "Romberg", "Faber"}
)

CUSTOM_RECOGNIZERS = (
    PatternRecognizer(
        supported_entity="PERSON",
        name="labelled_name_recognizer",
        # a capitalised name of 2-3 words right after a "Patient:", "Name:" or "Re:" label
        patterns=[
            Pattern(
                "labelled_name",
                r"(?<=\b(?:Patient|Name|Re):[ \t]{1,4})[A-Z][a-z]+(?:[ ][A-Z][a-z'-]+){1,2}\b",
                0.7,
            )
        ],
        global_regex_flags=0,
    ),
    PatternRecognizer(
        supported_entity="MRN",
        name="mrn_recognizer",
        patterns=[Pattern("mrn", r"\b[A-Z]\d{7}\b", 0.6)],
        context=["mrn", "medical record"],
        global_regex_flags=0,
    ),
    PatternRecognizer(
        supported_entity="MEMBER_ID",
        name="member_id_recognizer",
        patterns=[Pattern("member_id", r"\b[A-Z]{3}\d{9}\b", 0.6)],
        context=["member", "subscriber", "id"],
        global_regex_flags=0,
    ),
    PatternRecognizer(
        supported_entity="DATE_OF_BIRTH",
        name="date_of_birth_recognizer",
        patterns=[
            Pattern(
                "mm/dd/yyyy", r"\b(?:0[1-9]|1[0-2])/(?:0[1-9]|[12]\d|3[01])/(?:19|20)\d{2}\b", 0.6
            )
        ],
        context=["dob", "birth", "born"],
    ),
    PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        name="local_phone_recognizer",
        patterns=[Pattern("ddd-dddd", r"(?<![\d-])\d{3}-\d{4}(?![\d-])", 0.5)],
        context=["phone", "call", "callback", "tel", "fax"],
    ),
)


@dataclass(frozen=True)
class RedactedSpan:
    start: int  # offsets in the original text, end exclusive
    end: int
    entity: str
    placeholder: str


@dataclass(frozen=True)
class Redaction:
    text: str
    spans: tuple[RedactedSpan, ...]
    # placeholder -> original value; in memory for the request only, never logged or stored
    mapping: dict[str, str] = field(repr=False)

    def to_original(self, start: int, end: int) -> tuple[int, int]:
        """Offsets in the original text for [start, end) in the redacted text. A position inside
        a placeholder widens to the whole original value it replaced."""
        return self._map(start, is_end=False), self._map(end, is_end=True)

    def _map(self, pos: int, *, is_end: bool) -> int:
        shift = 0  # original minus redacted offset, from the placeholders before `pos`
        for span in self.spans:  # in text order
            red_start = span.start - shift
            red_end = red_start + len(span.placeholder)
            if pos < red_start or (is_end and pos == red_start):
                break
            if pos < red_end or (is_end and pos == red_end):
                return span.end if is_end else span.start
            shift += (span.end - span.start) - len(span.placeholder)
        return pos + shift

    def restore(self, text: str) -> str:
        """Put the original values back in place of the placeholders."""
        if not self.mapping:
            return text
        pattern = re.compile("|".join(re.escape(p) for p in self.mapping))
        return pattern.sub(lambda m: self.mapping[m.group(0)], text)

    def restore_json(self, text: str) -> str:
        """`restore` for a JSON document: original values are JSON-escaped."""
        if not self.mapping:
            return text
        pattern = re.compile("|".join(re.escape(p) for p in self.mapping))
        return pattern.sub(lambda m: json.dumps(self.mapping[m.group(0)])[1:-1], text)


@lru_cache(maxsize=1)
def _analyzer() -> AnalyzerEngine:
    provider = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": SPACY_MODEL}],
            # only PERSON is used from the NER model; the other labels are dropped quietly
            "ner_model_configuration": {"labels_to_ignore": list(IGNORED_NER_LABELS)},
        }
    )
    analyzer = AnalyzerEngine(nlp_engine=provider.create_engine(), supported_languages=["en"])
    for recognizer in CUSTOM_RECOGNIZERS:
        analyzer.registry.add_recognizer(recognizer)
    return analyzer


def find_phi(text: str) -> list[RecognizerResult]:
    """PHI spans Presidio finds, overlaps resolved (longer span, then higher score, wins)."""
    found = _analyzer().analyze(
        text=text, language="en", entities=list(ENTITIES), score_threshold=SCORE_THRESHOLD
    )
    found = [_trim_person(r, text) for r in found]
    found.sort(key=lambda r: (-(r.end - r.start), -r.score, r.start))
    kept: list[Found] = []
    for r in found:
        if all(r.end <= k.start or r.start >= k.end for k in kept):
            kept.append(r)
    kept = [r for r in kept if not _not_a_person(r, text)]
    # a name found once is redacted wherever else it appears in the text
    names = {text[r.start : r.end] for r in kept if r.entity_type == "PERSON"}
    for name in sorted(names, key=len, reverse=True):
        for m in re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)", text):
            if all(m.end() <= k.start or m.start() >= k.end for k in kept):
                kept.append(Found("PERSON", m.start(), m.end(), 0.7))
    kept.sort(key=lambda r: r.start)
    return [RecognizerResult(r.entity_type, r.start, r.end, r.score) for r in kept]


def _trim_person(r: Found, text: str) -> Found:
    """Cut a PERSON span at a line break or a run of 2+ spaces (NER can run on into a label)."""
    if r.entity_type != "PERSON":
        return r
    gap = re.search(r"\n| {2,}|\t", text[r.start : r.end])
    return Found("PERSON", r.start, r.start + gap.start(), r.score) if gap else r


def _not_a_person(r: Found, text: str) -> bool:
    """NER PERSON spans that are not names: containing digits (spinal levels), or an eponym."""
    if r.entity_type != "PERSON":
        return False
    value = text[r.start : r.end]
    return any(ch.isdigit() for ch in value) or value in EPONYMS


def redact(text: str) -> Redaction:
    """Text with PHI replaced by placeholders, the spans replaced, and the in-memory mapping."""
    results = find_phi(text)
    by_value: dict[tuple[str, str], str] = {}
    counts: dict[str, int] = {}
    spans: list[RedactedSpan] = []
    for r in results:
        key = (r.entity_type, text[r.start : r.end])
        if key not in by_value:
            counts[r.entity_type] = counts.get(r.entity_type, 0) + 1
            by_value[key] = f"<{r.entity_type}_{counts[r.entity_type]}>"
        spans.append(RedactedSpan(r.start, r.end, r.entity_type, by_value[key]))
    operators = {
        entity: OperatorConfig("custom", {"lambda": lambda value, e=entity: by_value[(e, value)]})
        for entity in {r.entity_type for r in results}
    }
    # spans never overlap here, and adjacent ones must stay apart for the value lookup
    out = AnonymizerEngine().anonymize(  # type: ignore[no-untyped-call]
        text=text,
        analyzer_results=results,
        operators=operators,
        conflict_resolution=ConflictResolutionStrategy.REMOVE_INTERSECTIONS,
        merge_entities_with_spaces=False,
    )
    return Redaction(
        text=out.text,
        spans=tuple(spans),
        mapping={p: v for (_, v), p in by_value.items()},
    )
