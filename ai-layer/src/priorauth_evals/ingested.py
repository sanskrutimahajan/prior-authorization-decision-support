"""Ingest a case's documents for evaluation runs, with a local cache (OCR is the slow step).

The cache lives under the gitignored `paths.cache_dir`; an entry is keyed by the PDF's bytes, the
ingest settings and the OCR engine version, so any change to those re-ingests.

A document that cannot be read (IngestError: corrupt PDF, OCR crash or timeout) is listed in
`unreadable` with the reason and the case goes on without it; failures are not cached, so a re-run
tries again. Its fields then score as not found, and run.json lists the document.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from priorauth.config import IngestSettings
from priorauth.ingest.pdf import IngestedDocument, IngestError, OcrEngine, ingest_pdf


@dataclass(frozen=True)
class IngestedCase:
    documents: dict[str, IngestedDocument]
    unreadable: dict[str, str] = field(default_factory=dict)  # doc_id -> reason


def _cache_key(data: bytes, settings: IngestSettings, ocr: OcrEngine) -> str:
    h = hashlib.sha256(data)
    h.update(json.dumps(settings.model_dump(), sort_keys=True).encode())
    h.update(ocr.name.encode())
    return h.hexdigest()


def ingest_case(
    case_dir: Path,
    settings: IngestSettings,
    ocr: OcrEngine,
    cache_dir: Path | None = None,
) -> IngestedCase:
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    out: dict[str, IngestedDocument] = {}
    unreadable: dict[str, str] = {}
    for d in meta["documents"]:
        data = (case_dir / d["file"]).read_bytes()
        cached = cache_dir / f"{_cache_key(data, settings, ocr)}.json" if cache_dir else None
        if cached and cached.exists():
            doc = IngestedDocument.model_validate_json(cached.read_text(encoding="utf-8"))
            # the key is the content, so identical PDFs share an entry: keep this document's own
            # ID and type, not those of the document that filled the entry
            doc = doc.model_copy(update={"doc_id": d["doc_id"], "doc_type": d["type"]})
        else:
            try:
                doc = ingest_pdf(d["doc_id"], d["type"], data, settings, ocr)
            except IngestError as e:
                unreadable[d["doc_id"]] = str(e)
                continue
            if cached:
                cached.parent.mkdir(parents=True, exist_ok=True)
                tmp = cached.with_name(f"{cached.name}.{os.getpid()}.tmp")
                tmp.write_text(doc.model_dump_json(), encoding="utf-8")
                os.replace(tmp, cached)  # never leave a partial entry behind
        out[d["doc_id"]] = doc
    return IngestedCase(out, unreadable)
