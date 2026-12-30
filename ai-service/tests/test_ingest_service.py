"""Document Intelligence OCR (with a fake client) and the /ingest endpoint (PLAN.md Phase 3 Task 2).
No calls to Azure; the live check is in tests/integration/test_ingest_live.py."""

from __future__ import annotations

import base64
import io
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from azure.ai.documentintelligence.models import AnalyzeResult
from azure.core.exceptions import HttpResponseError, ServiceRequestError
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings, get_settings
from app.ingest import make_ocr
from app.ingest.docintel import MODEL_ID, DocumentIntelligenceOcr
from app.ingest.pdf import OcrResult, OcrUnavailable
from app.ingest.tesseract import TesseractOcr
from app.main import app, get_ocr
from evals.generators.charts import DEFAULT_SEED, generate, render

SETTINGS = Settings(_env_file=None, docintel_min_interval_s=0)
RESULT = {
    "pages": [
        {
            "pageNumber": 1,
            "lines": [{"content": "PHYSICAL THERAPY"}, {"content": "Completed 6 weeks."}],
            "words": [
                {"content": "PHYSICAL", "confidence": 0.9},
                {"content": "6", "confidence": 0.7},
            ],
        }
    ]
}


class FakePoller:
    def __init__(self, result: AnalyzeResult) -> None:
        self._result = result

    def result(self, timeout: float | None = None) -> AnalyzeResult:
        return self._result

    def done(self) -> bool:
        return True


class FakeClient:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._error = error

    def begin_analyze_document(self, model_id: str, body: io.BytesIO, **kw: Any) -> FakePoller:
        self.calls.append({"model_id": model_id, "body": body.read(), **kw})
        if self._error:
            raise self._error
        return FakePoller(AnalyzeResult(RESULT))


def _image() -> Image.Image:
    return Image.new("L", (40, 20), 255)


def _ocr(client: FakeClient, settings: Settings = SETTINGS) -> DocumentIntelligenceOcr:
    return DocumentIntelligenceOcr(settings, client)  # type: ignore[arg-type]


# --- Document Intelligence ------------------------------------------------------------------


def test_one_page_png_goes_to_the_layout_model_and_lines_become_the_text() -> None:
    client = FakeClient()
    out = _ocr(client).recognize(_image())
    assert out == OcrResult(text="PHYSICAL THERAPY\nCompleted 6 weeks.", confidence=80.0)
    (call,) = client.calls
    assert call["model_id"] == MODEL_ID == "prebuilt-layout" and call["pages"] == "1"
    assert call["body"].startswith(b"\x89PNG")


@pytest.mark.parametrize(
    "error",
    [HttpResponseError(message="quota exceeded"), ServiceRequestError("connection refused")],
)
def test_service_errors_become_ocr_unavailable(error: Exception) -> None:
    with pytest.raises(OcrUnavailable):
        _ocr(FakeClient(error)).recognize(_image())


def test_requests_are_spaced_for_the_free_tier() -> None:
    ocr = _ocr(FakeClient(), Settings(_env_file=None, docintel_min_interval_s=0.2))
    start = time.monotonic()
    ocr.recognize(_image())
    ocr.recognize(_image())
    assert time.monotonic() - start >= 0.2


def test_make_ocr_picks_the_configured_backend() -> None:
    assert isinstance(make_ocr(Settings(_env_file=None, ocr_backend="tesseract")), TesseractOcr)
    configured = Settings(
        _env_file=None,
        azure_document_intelligence_endpoint="https://r.cognitiveservices.azure.com/",
        azure_document_intelligence_key="k-test-123",
    )
    assert configured.ocr_configured
    assert isinstance(make_ocr(configured), DocumentIntelligenceOcr)
    assert not SETTINGS.ocr_configured
    with pytest.raises(ValueError):
        make_ocr(SETTINGS)


# --- /ingest --------------------------------------------------------------------------------


class FakeOcr:
    name = "fake 1.0"

    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    def recognize(self, image: Image.Image) -> OcrResult:
        if self._error:
            raise self._error
        return OcrResult(text="Scanned text.", confidence=91.0)


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("charts")
    render(
        [c for c in generate(DEFAULT_SEED) if c.id in ("chart-05", "chart-14")], DEFAULT_SEED, out
    )
    return out


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def _body(data: bytes, doc_id: str = "d1") -> dict[str, str]:
    return {"doc_id": doc_id, "doc_type": "referral", "data": base64.b64encode(data).decode()}


def _use(ocr: FakeOcr, settings: Settings = SETTINGS) -> None:
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_ocr] = lambda: ocr


def test_ingest_returns_pages_with_their_method(client: TestClient, pdfs: Path) -> None:
    _use(FakeOcr())
    scanned = client.post(
        "/ingest", json=_body((pdfs / "chart-14" / "chart-14-referral.pdf").read_bytes())
    )
    assert scanned.status_code == 200
    assert scanned.json()["pages"] == [
        {"page": 1, "text": "Scanned text.", "method": "ocr", "ocr_confidence": 91.0}
    ]
    assert scanned.json()["ocr_engine"] == "fake 1.0"
    text = client.post(
        "/ingest", json=_body((pdfs / "chart-14" / "chart-14-pt_note.pdf").read_bytes())
    )
    assert text.status_code == 200 and text.json()["ocr_engine"] is None
    assert {p["method"] for p in text.json()["pages"]} == {"text_layer"}


def test_ingest_answers_503_when_ocr_is_not_configured(client: TestClient, pdfs: Path) -> None:
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    r = client.post(
        "/ingest", json=_body((pdfs / "chart-14" / "chart-14-referral.pdf").read_bytes())
    )
    assert r.status_code == 503


def test_ingest_limits_size_and_pages(client: TestClient, pdfs: Path) -> None:
    data = (pdfs / "chart-05" / "chart-05-progress_note.pdf").read_bytes()  # 2 pages
    _use(FakeOcr(), Settings(_env_file=None, ingest_max_bytes=100))
    assert client.post("/ingest", json=_body(data)).status_code == 413
    _use(FakeOcr(), Settings(_env_file=None, ingest_max_pages=1))
    assert client.post("/ingest", json=_body(data)).status_code == 413
    _use(FakeOcr(), Settings(_env_file=None, ingest_max_pages=2))
    assert client.post("/ingest", json=_body(data)).status_code == 200


def test_ingest_rejects_bad_input_and_reports_ocr_outages(client: TestClient, pdfs: Path) -> None:
    _use(FakeOcr())
    assert client.post("/ingest", json=_body(b"not a pdf")).status_code == 422
    bad_b64 = {"doc_id": "d", "doc_type": "referral", "data": "%%%"}
    assert client.post("/ingest", json=bad_b64).status_code == 422
    _use(FakeOcr(OcrUnavailable("Document Intelligence answered 401")))
    r = client.post(
        "/ingest", json=_body((pdfs / "chart-14" / "chart-14-referral.pdf").read_bytes())
    )
    assert r.status_code == 502
