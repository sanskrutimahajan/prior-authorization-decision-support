"""Format of a synthetic multi-page chart case (PLAN.md Phase 3 Task 1).

A chart is several documents (progress note, physical therapy note, imaging report, referral),
each laid out into pages and rendered to a PDF. The page text is the source of truth: every
expected quote and every planted PHI span is a (document, page, start, end) range of it, so a
later step can check page references and redaction against known positions.

`expected` holds one entry per lumbar evidence field (`EVIDENCE_FIELDS`): the value and every
quote that supports it, across documents. Two documents that agree give one value with two
quotes; two that disagree give null with a CONFLICT warning (the conflicting quotes are listed in
`conflicts`). scopeMatch is computed from diagnosis and treatment, so it has no quote of its own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.evidence import EvidenceWarning

DocType = Literal["progress_note", "pt_note", "pt_log", "imaging_report", "referral", "fax_cover"]
PhiEntity = Literal["PERSON", "DATE_OF_BIRTH", "MRN", "MEMBER_ID", "PHONE_NUMBER"]


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Span(_Frozen):
    doc_id: str
    page: int  # 1-based
    start: int  # offsets into that page's text
    end: int
    text: str


class ChartDocument(_Frozen):
    doc_id: str
    doc_type: DocType
    scanned: bool  # image-only PDF (no text layer)
    geometry: str
    page_texts: list[str]


class ChartField(_Frozen):
    value: bool | float | str | None
    quotes: list[Span]


class PhiSpan(Span):
    entity: PhiEntity


class ChartCase(_Frozen):
    id: str
    split: Literal["dev", "test"]
    variant: str  # complete, negated, absent, conflict_pt, conflict_symptoms, agreement, ...
    held_out_formats: list[str]  # layouts that appear only in the test split
    documents: list[ChartDocument]
    expected: dict[str, ChartField]
    conflicts: dict[str, list[Span]]  # field -> the quotes that disagree
    expected_warnings: list[EvidenceWarning]
    phi: list[PhiSpan]

    @property
    def pages(self) -> int:
        return sum(len(d.page_texts) for d in self.documents)


def load_charts(path: Path) -> list[ChartCase]:
    return [
        ChartCase.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
