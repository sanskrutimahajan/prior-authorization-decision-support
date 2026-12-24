from fastapi.testclient import TestClient

from app import __version__
from app.main import app

client = TestClient(app)


def test_health_reports_ok_and_version() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_health_is_in_the_openapi_spec() -> None:
    # Phase 5 generates the Power Apps custom connector from this spec.
    paths = client.get("/openapi.json").json()["paths"]
    assert "/health" in paths and "get" in paths["/health"]
