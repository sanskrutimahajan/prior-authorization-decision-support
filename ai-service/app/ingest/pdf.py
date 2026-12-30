"""Turn a PDF into per-page text, keeping page numbers and how each page's text was obtained.

Each page's embedded text layer is used when it has enough characters; otherwise the page is
rendered to an image and passed to an OCR engine. Input is (document ID, document type, PDF bytes):
a FHIR R4 DocumentReference carries a type and its content as an Attachment with a content type and
data (https://hl7.org/fhir/R4/documentreference.html), so a FHIR adapter only needs to unwrap it.

Ported from ai-layer `priorauth/ingest/pdf.py` (tag `archive/ai-layer-snapshot`), with a cache added
(`ingest_pdf_cached`) keyed by the file bytes, the ingestion settings and the OCR engine version.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal, Protocol

import pypdfium2 as pdfium
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings


class IngestError(Exception):
    """A document could not be read: corrupt PDF, or OCR failed or timed out on one of its pages."""


class OcrUnavailable(IngestError):
    """The OCR service could not be reached or refused the request (not the document's fault)."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PageText(_Strict):
    page: int = Field(ge=1)
    text: str
    method: Literal["text_layer", "ocr"]
    ocr_confidence: float | None = None  # mean word confidence 0-100, OCR pages only


class IngestedDocument(_Strict):
    doc_id: str = Field(min_length=1)
    doc_type: str = Field(min_length=1)
    source_sha256: str
    ocr_engine: str | None = None  # engine and version, if any page was OCR'd
    pages: list[PageText] = Field(min_length=1)

    @property
    def text_by_page(self) -> dict[int, str]:
        return {p.page: p.text for p in self.pages}


class OcrResult(_Strict):
    text: str
    confidence: float | None


class OcrEngine(Protocol):
    @property
    def name(self) -> str:
        """Engine name and version, recorded with every OCR'd document."""
        ...

    def recognize(self, image: Image.Image) -> OcrResult: ...


def normalize_layer_text(text: str) -> str:
    """Text-layer output uses CRLF and may carry trailing spaces; keep words and line breaks."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def has_text_layer(text: str, min_chars: int) -> bool:
    return sum(1 for ch in text if not ch.isspace()) >= min_chars


def ingest_pdf(
    doc_id: str,
    doc_type: str,
    data: bytes,
    settings: Settings,
    ocr: OcrEngine,
) -> IngestedDocument:
    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as e:
        raise IngestError(f"cannot open PDF: {e}") from e
    pages: list[PageText] = []
    used_ocr = False
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            layer = normalize_layer_text(page.get_textpage().get_text_range())
            if has_text_layer(layer, settings.ingest_min_text_chars):
                pages.append(PageText(page=i + 1, text=layer, method="text_layer"))
                continue
            image = page.render(scale=settings.ocr_dpi / 72, grayscale=True).to_pil()
            result = ocr.recognize(image)
            used_ocr = True
            pages.append(
                PageText(
                    page=i + 1,
                    text=result.text,
                    method="ocr",
                    ocr_confidence=result.confidence,
                )
            )
    except pdfium.PdfiumError as e:
        raise IngestError(f"cannot read PDF page {len(pages) + 1}: {e}") from e
    finally:
        pdf.close()
    return IngestedDocument(
        doc_id=doc_id,
        doc_type=doc_type,
        source_sha256=hashlib.sha256(data).hexdigest(),
        ocr_engine=ocr.name if used_ocr else None,
        pages=pages,
    )


def _ingest_settings(settings: Settings) -> dict[str, object]:
    return {
        "min_text_chars": settings.ingest_min_text_chars,
        "ocr_dpi": settings.ocr_dpi,
        "tesseract_psm": settings.tesseract_psm,
        "tesseract_lang": settings.tesseract_lang,
    }


def ingest_pdf_cached(
    doc_id: str,
    doc_type: str,
    data: bytes,
    settings: Settings,
    ocr: OcrEngine,
    cache_dir: Path | None = None,
) -> IngestedDocument:
    """`ingest_pdf` with a file cache keyed by the PDF bytes, the ingestion settings and the OCR
    engine name and version, so a repeat run does not OCR again. The ids are not part of the key."""
    folder = cache_dir or settings.ingest_cache_dir
    key = hashlib.sha256(
        json.dumps(
            {
                "pdf": hashlib.sha256(data).hexdigest(),
                "settings": _ingest_settings(settings),
                "ocr": ocr.name,
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    path = folder / f"{key}.json"
    if path.exists():
        cached = IngestedDocument.model_validate_json(path.read_text(encoding="utf-8"))
        return cached.model_copy(update={"doc_id": doc_id, "doc_type": doc_type})
    doc = ingest_pdf(doc_id, doc_type, data, settings, ocr)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(doc.model_dump_json(), encoding="utf-8")
    tmp.replace(path)
    return doc
