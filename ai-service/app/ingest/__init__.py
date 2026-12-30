"""Document ingestion: PDF pages to text with page numbers (text layer, else OCR)."""

from __future__ import annotations

from app.config import Settings
from app.ingest.pdf import OcrEngine


def make_ocr(settings: Settings) -> OcrEngine:
    """The OCR engine OCR_BACKEND names (Document Intelligence by default, or local Tesseract)."""
    if settings.ocr_backend == "tesseract":
        from app.ingest.tesseract import TesseractOcr

        return TesseractOcr(settings)
    from app.ingest.docintel import DocumentIntelligenceOcr

    return DocumentIntelligenceOcr(settings)
