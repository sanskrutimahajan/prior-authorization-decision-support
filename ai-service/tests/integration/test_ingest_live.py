"""Document Intelligence on one scanned synthetic chart page. Skipped unless it is configured.

Run with `uv run pytest -m integration tests/integration/test_ingest_live.py`. It sends one page
(free within the F0 tier's monthly pages; $0.01 on S0). Set AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT
and AZURE_DOCUMENT_INTELLIGENCE_KEY.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.grounding.locate import GroundedQuote, ground_quote
from app.ingest.docintel import DocumentIntelligenceOcr
from app.ingest.pdf import ingest_pdf
from evals.generators.charts import DEFAULT_SEED, generate, render

SETTINGS = Settings(ocr_backend="document_intelligence")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not SETTINGS.ocr_configured, reason="Document Intelligence is not configured"
    ),
]


def test_scanned_page_is_read_and_every_quote_grounds(tmp_path: Path) -> None:
    case = next(c for c in generate(DEFAULT_SEED) if c.id == "chart-04")  # scanned progress note
    render([case], DEFAULT_SEED, tmp_path)
    doc = next(d for d in case.documents if d.scanned)
    assert len(doc.page_texts) == 1
    data = (tmp_path / case.id / f"{doc.doc_id}.pdf").read_bytes()
    out = ingest_pdf(doc.doc_id, doc.doc_type, data, SETTINGS, DocumentIntelligenceOcr(SETTINGS))
    assert [p.method for p in out.pages] == ["ocr"]
    assert out.ocr_engine is not None and "Document Intelligence" in out.ocr_engine
    for q in (q for f in case.expected.values() for q in f.quotes if q.doc_id == doc.doc_id):
        g = ground_quote(q.text, out.pages, SETTINGS.ocr_quote_max_error_rate, q.page)
        assert isinstance(g, GroundedQuote) and g.page == q.page, q.text
