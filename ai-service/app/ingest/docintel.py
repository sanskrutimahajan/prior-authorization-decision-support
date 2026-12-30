"""OCR with Azure AI Document Intelligence (prebuilt layout model), the deployed path.

Only pages without a text layer reach it: `ingest_pdf` renders each such page to an image and
calls `recognize`, so every request is one page. That fits the free tier (F0), which analyses only
the first two pages of a request and allows one request per second, and it means text-layer pages
are never sent. The page text is the layout model's lines joined with line breaks; the confidence is
the mean word confidence (0-100), as for Tesseract.

SDK: azure-ai-documentintelligence (`DocumentIntelligenceClient.begin_analyze_document`, model
"prebuilt-layout", API 2024-11-30). The SDK retries throttled (429) and transient errors itself.
"""

from __future__ import annotations

import io
import threading
import time

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence import __version__ as sdk_version
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import AzureError, HttpResponseError
from PIL import Image

from app.config import Settings
from app.ingest.pdf import OcrResult, OcrUnavailable

MODEL_ID = "prebuilt-layout"


class DocumentIntelligenceOcr:
    def __init__(
        self, settings: Settings, client: DocumentIntelligenceClient | None = None
    ) -> None:
        if client is None:
            if not (
                settings.azure_document_intelligence_endpoint
                and settings.azure_document_intelligence_key
            ):
                raise ValueError("Document Intelligence is not configured")
            client = DocumentIntelligenceClient(
                settings.azure_document_intelligence_endpoint,
                AzureKeyCredential(settings.azure_document_intelligence_key.get_secret_value()),
            )
        self._client = client
        self._min_interval = settings.docintel_min_interval_s
        self._timeout = settings.ocr_timeout_s
        self._lock = threading.Lock()
        self._last = 0.0

    @property
    def name(self) -> str:
        return (
            f"Azure Document Intelligence {MODEL_ID} (azure-ai-documentintelligence {sdk_version})"
        )

    def recognize(self, image: Image.Image) -> OcrResult:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        buf.seek(0)
        with self._lock:  # the free tier allows one analyze request per second
            wait = self._last + self._min_interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        try:
            poller = self._client.begin_analyze_document(MODEL_ID, buf, pages="1")
            result = poller.result(timeout=self._timeout)
            if not poller.done():
                raise OcrUnavailable(f"Document Intelligence took over {self._timeout} s")
        except HttpResponseError as e:
            raise OcrUnavailable(
                f"Document Intelligence answered {e.status_code}: {e.reason}"
            ) from e
        except AzureError as e:
            raise OcrUnavailable(f"Document Intelligence could not be reached: {e}") from e
        pages = result.pages or []
        lines = [line.content for page in pages for line in (page.lines or [])]
        confs = [w.confidence for page in pages for w in (page.words or [])]
        confidence = round(100 * sum(confs) / len(confs), 2) if confs else None
        return OcrResult(text="\n".join(lines), confidence=confidence)
