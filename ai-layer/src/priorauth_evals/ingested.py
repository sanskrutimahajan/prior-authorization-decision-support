"""Ingest a case's documents for evaluation runs, with a local cache (OCR is the slow step).

The cache lives under the gitignored `paths.cache_dir`; an entry is keyed by the PDF's bytes, the
ingest settings and the OCR engine version, so any change to those re-ingests.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from priorauth.config import IngestSettings
from priorauth.ingest.pdf import IngestedDocument, OcrEngine, ingest_pdf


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
) -> dict[str, IngestedDocument]:
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    out: dict[str, IngestedDocument] = {}
    for d in meta["documents"]:
        data = (case_dir / d["file"]).read_bytes()
        cached = cache_dir / f"{_cache_key(data, settings, ocr)}.json" if cache_dir else None
        if cached and cached.exists():
            doc = IngestedDocument.model_validate_json(cached.read_text(encoding="utf-8"))
        else:
            doc = ingest_pdf(d["doc_id"], d["type"], data, settings, ocr)
            if cached:
                cached.parent.mkdir(parents=True, exist_ok=True)
                cached.write_text(doc.model_dump_json(), encoding="utf-8")
        out[d["doc_id"]] = doc
    return out
