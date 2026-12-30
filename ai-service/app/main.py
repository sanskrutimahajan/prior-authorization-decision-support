"""FastAPI application. Routers are added here as each PLAN.md task lands."""

from __future__ import annotations

from typing import Annotated, Literal

import pypdfium2 as pdfium
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import Base64Bytes, BaseModel, ConfigDict, Field

from app import __version__
from app.config import Settings, get_settings
from app.extraction.service import extract_evidence
from app.ingest import make_ocr
from app.ingest.pdf import IngestedDocument, IngestError, OcrEngine, OcrUnavailable, ingest_pdf
from app.llm import ChatModel, LLMUnavailable, make_model
from app.redaction import redact
from app.schemas.extraction import ExtractRequest, ExtractResult


class Health(BaseModel):
    status: Literal["ok"]
    version: str


app = FastAPI(title="Prior Authorization AI Service", version=__version__)

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_model(settings: SettingsDep) -> ChatModel:
    if not settings.model_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "model is not configured")
    return make_model(settings)


def get_ocr(settings: SettingsDep) -> OcrEngine:
    if not settings.ocr_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "OCR is not configured")
    return make_ocr(settings)


class IngestRequest(BaseModel):
    """One PDF document, base64-encoded (as in a FHIR R4 DocumentReference attachment)."""

    model_config = ConfigDict(extra="forbid")
    doc_id: str = Field(min_length=1, max_length=200)
    doc_type: str = Field(min_length=1, max_length=100)
    data: Base64Bytes


@app.get("/health")
def health() -> Health:
    """Liveness check: the process is up. It makes no calls to other services."""
    return Health(status="ok", version=__version__)


@app.post(
    "/extract",
    responses={
        413: {"description": "Document longer than the configured limit"},
        502: {"description": "The model could not be reached"},
        503: {"description": "The model is not configured"},
    },
)
def extract(
    body: ExtractRequest,
    settings: SettingsDep,
    model: Annotated[ChatModel, Depends(get_model)],
) -> ExtractResult:
    """Suggest evidence values with verbatim quotes for a reviewer to confirm. Never decides."""
    if len(body.document_text) > settings.max_document_chars:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"document has {len(body.document_text)} characters; the limit is "
            f"{settings.max_document_chars}",
        )
    if not settings.redact_phi:
        try:
            return extract_evidence(body.document_text, model, settings)
        except LLMUnavailable as e:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    # PHI is replaced before the model sees the text; the mapping stays in this request only.
    # Quotes are checked against the redacted text, then the original values are put back.
    redaction = redact(body.document_text)
    try:
        result = extract_evidence(redaction.text, model, settings)
    except LLMUnavailable as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, redaction.restore(str(e))) from e
    return ExtractResult.model_validate_json(redaction.restore_json(result.model_dump_json()))


@app.post(
    "/ingest",
    responses={
        413: {"description": "File larger, or with more pages, than the configured limits"},
        422: {"description": "Not a readable PDF"},
        502: {"description": "The OCR service could not be reached"},
        503: {"description": "OCR is not configured"},
    },
)
def ingest(
    body: IngestRequest,
    settings: SettingsDep,
    ocr: Annotated[OcrEngine, Depends(get_ocr)],
) -> IngestedDocument:
    """Text of each page with its page number and how it was read (text layer or OCR)."""
    if len(body.data) > settings.ingest_max_bytes:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"file has {len(body.data)} bytes; the limit is {settings.ingest_max_bytes}",
        )
    try:
        pdf = pdfium.PdfDocument(body.data)
        pages = len(pdf)
        pdf.close()
    except pdfium.PdfiumError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"cannot open PDF: {e}") from e
    if pages > settings.ingest_max_pages:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"PDF has {pages} pages; the limit is {settings.ingest_max_pages}",
        )
    try:
        return ingest_pdf(body.doc_id, body.doc_type, body.data, settings, ocr)
    except OcrUnavailable as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    except IngestError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from e
