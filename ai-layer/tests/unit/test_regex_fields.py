"""The regex field baseline answers through the same validation path as the model."""

from __future__ import annotations

from priorauth.config import PROJECT_ROOT
from priorauth.ingest.pdf import IngestedDocument, PageText
from priorauth.policy.fields import load_fieldset
from priorauth_evals.baselines.regex_fields import run_case

FS = load_fieldset(PROJECT_ROOT / "packs/medicare/dme-mac/cpap/v1.2/extraction/fields.yaml")
REPORT = """Summit Sleep Laboratory
Patient: Ann Lee   DOB: 1960-01-02   MRN: 1
Study date: 05/08/2026
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, effort)
Interpreting and supervising physician: Dr. Helen Okafor, MD
Total recording time: 366 minutes
Total apneas + hypopneas: 143
AHI: 23.4 events/hour
Oxygen saturation nadir: 85%
Scoring: hypopneas scored for a >=30% reduction in airflow lasting >=10 seconds with >=4% oxygen
desaturation.
Impression: Obstructive sleep apnea, moderate (G47.33)."""
NOTE = """Clinic
Patient: Ann Lee   DOB: 1960-01-02
Date of service: 04/20/2026
Denies excessive daytime sleepiness,
insomnia or mood changes.
Family history: father with hypertension."""


def _doc(doc_id: str, doc_type: str, text: str) -> IngestedDocument:
    return IngestedDocument(
        doc_id=doc_id,
        doc_type=doc_type,
        source_sha256="x",
        pages=[PageText(page=1, text=text, method="text_layer")],
    )


def test_regex_baseline_end_to_end() -> None:
    case = run_case(
        "c1",
        [
            _doc("sleep_report_1", "sleep_report", REPORT),
            _doc("office_note_1", "office_note", NOTE),
        ],
        FS,
        30,
    )
    got = {f.field_id: (f.status, f.values) for f in case.fields}
    assert got["sleep_test_date"] == ("found", ["2026-05-08"])
    assert got["sleep_test_type"] == ("found", ["hst_type_iii"])
    assert got["sleep_test_channels"] == ("found", [4])
    assert got["recording_hours"] == ("found", [6.1])
    assert got["respiratory_event_index"] == ("found", [23.4])
    assert got["respiratory_event_count"] == ("found", [143])
    assert got["hypopnea_desaturation_pct"] == ("found", [4.0])
    assert got["osa_diagnosis"] == ("found", ["present"])
    assert got["test_supervising_physician"] == ("found", ["Helen Okafor"])
    assert got["evaluation_visit_date"] == ("found", ["2026-04-20"])
    assert got["comorbid_conditions"] == ("found", ["hypertension|family"])
    assert set(got["sleep_symptoms"][1]) == {
        "excessive daytime sleepiness|negated",
        "insomnia|negated",
        "mood disorders|negated",
    }
    assert got["test_ordering_physician"][0] == "not_found"
    assert case.model == "regex-fields-v1"
    assert [v.status for v in case.validations] == ["pass", "pass"]
