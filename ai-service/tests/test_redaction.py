"""PHI redaction (PLAN.md Phase 3): placeholders, restore, evidence left alone, the redaction
eval's scoring, and the acceptance check that no planted PHI reaches the model through /extract."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app, get_model
from app.redaction import find_phi, redact
from app.schemas.evidence import EVIDENCE_FIELDS
from evals.generators.charts import DEFAULT_SEED, generate
from evals.run_redaction import check_targets, score
from tests.fakes import FakeModel, reply

HEADER = "Patient: Riley Vance   DOB: 01/02/1981   MRN: A2155632"


def test_values_become_numbered_placeholders_and_restore() -> None:
    text = f"{HEADER}\nRiley Vance reports pain. Re: Riley Vance   Member ID: ZXK876771383\n"
    text += "Questions: call 555-0142."
    r = redact(text)
    assert r.text == (
        "Patient: <PERSON_1>   DOB: <DATE_OF_BIRTH_1>   MRN: <MRN_1>\n"
        "<PERSON_1> reports pain. Re: <PERSON_1>   Member ID: <MEMBER_ID_1>\n"
        "Questions: call <PHONE_NUMBER_1>."
    )
    assert r.restore(r.text) == text
    assert {s.entity for s in r.spans} == {
        "PERSON", "DATE_OF_BIRTH", "MRN", "MEMBER_ID", "PHONE_NUMBER"
    }  # fmt: skip
    assert "Riley" not in repr(r)  # the mapping is never printed


def test_evidence_is_not_redacted() -> None:
    text = (
        "Low back pain radiating to the leg for 9 months. Completed 6 weeks of physical therapy "
        "on 2026-03-01. MRI of the lumbar spine without contrast. Request: Left L5 TFESI. "
        "Diagnosis: M54.16. Achilles reflex is trace on the right. L4-L5 disc protrusion."
    )
    assert find_phi(text) == []
    assert redact(text).text == text


def test_restore_json_escapes_values() -> None:
    r = redact("Patient: Dana O'Neil   DOB: 03/04/1975")
    doc = json.dumps({"quote": r.text})
    assert json.loads(r.restore_json(doc))["quote"] == "Patient: Dana O'Neil   DOB: 03/04/1975"


def test_scoring_counts_leaks_and_false_positives() -> None:
    cases = [c for c in generate(DEFAULT_SEED) if c.id == "chart-14"]
    result = score(cases)
    assert result["planted"] == len(cases[0].phi) and result["leaked"] == 0
    met = check_targets(
        result, [{"metric": "recall", "min": 1.0}, {"metric": "precision", "min": 0.9}]
    )
    assert all(t["met"] for t in met)


# --- acceptance: no planted PHI reaches the model --------------------------------------------

EMPTY_REPLY = json.dumps(
    {**{k: {"value": None, "quote": ""} for k in EVIDENCE_FIELDS}, "warnings": []}
)


def _returns(model: FakeModel) -> Callable[[], FakeModel]:
    return lambda: model


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_no_planted_phi_reaches_the_model_on_the_test_charts(client: TestClient) -> None:
    settings = Settings(_env_file=None)
    assert settings.redact_phi
    app.dependency_overrides[get_settings] = lambda: settings
    for case in (c for c in generate(DEFAULT_SEED) if c.split == "test"):
        model = FakeModel([reply(EMPTY_REPLY)])
        app.dependency_overrides[get_model] = _returns(model)
        text = "\n\n".join(t for d in case.documents for t in d.page_texts)
        assert client.post("/extract", json={"document_text": text}).status_code == 200
        sent = "\n".join(m["content"] for call in model.calls for m in call)
        assert sent, case.id
        for p in case.phi:
            assert p.text not in sent, (case.id, p.entity, p.text)


def test_quotes_with_placeholders_come_back_with_the_original_values(client: TestClient) -> None:
    text = f"{HEADER}\nLow back pain radiating to the leg for 9 months."
    answer = json.loads(EMPTY_REPLY)
    answer["symptomsDurationMonths"] = {
        "value": 9,
        "quote": "Low back pain radiating to the leg for 9 months.",
    }
    answer["diagnosis"] = {"value": None, "quote": ""}
    model = FakeModel([reply(json.dumps(answer))])
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    app.dependency_overrides[get_model] = lambda: model
    out = client.post("/extract", json={"document_text": text}).json()
    assert out["status"] == "ok"
    assert out["evidence"]["symptomsDurationMonths"]["value"] == 9
    assert "Riley Vance" not in json.dumps(model.calls)
