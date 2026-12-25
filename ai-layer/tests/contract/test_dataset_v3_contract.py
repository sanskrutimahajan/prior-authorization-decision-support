"""Contracts on dataset cpap-ds-v3 (pack v1.2): same cases as v2, PDFs, field-level answer key."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import pypdfium2 as pdfium
import pytest

from priorauth.policy.checklist import load_checklist
from priorauth.policy.fields import load_fieldset
from priorauth.schemas.answer_key import CaseKey, FieldMention
from priorauth.schemas.fields import FieldDef, FieldSet, FieldType
from priorauth_datagen.generate import keys_digest

pytestmark = pytest.mark.contract


def _norm(text: str) -> str:
    return " ".join(text.split())


def _load_keys(folder: Path) -> dict[str, CaseKey]:
    out = {}
    for p in sorted(folder.glob("*.json")):
        k = CaseKey.model_validate_json(p.read_text(encoding="utf-8"))
        out[k.case_id] = k
    return out


@pytest.fixture(scope="module")
def keys(cpap_v12_dir: Path) -> dict[str, CaseKey]:
    return _load_keys(cpap_v12_dir / "dataset" / "answer_keys")


@pytest.fixture(scope="module")
def fieldset(cpap_v12_dir: Path) -> FieldSet:
    return load_fieldset(cpap_v12_dir / "extraction" / "fields.yaml")


def test_same_cases_labels_and_split_as_v2(
    keys: dict[str, CaseKey], cpap_pack_dir: Path, cpap_v12_dir: Path
) -> None:
    v2 = _load_keys(cpap_pack_dir / "dataset" / "answer_keys")
    assert set(keys) == set(v2)
    for cid, k in keys.items():
        assert k.profile == v2[cid].profile
        assert [(c.criterion_id, c.expected, c.planting, c.hard_cases) for c in k.criteria] == [
            (c.criterion_id, c.expected, c.planting, c.hard_cases) for c in v2[cid].criteria
        ]
        assert k.expected_result is v2[cid].expected_result
    split = json.loads((cpap_v12_dir / "dataset" / "split-v3.json").read_text())
    old = json.loads((cpap_pack_dir / "dataset" / "split-v2.json").read_text())
    assert (split["dev"], split["test"]) == (old["dev"], old["test"])
    for name in ("dev", "test"):
        assert keys_digest([keys[c] for c in split[name]]) == split["answer_key_sha256"][name]
    manifest = json.loads((cpap_v12_dir / "dataset" / "dataset-manifest.json").read_text())
    assert keys_digest(list(keys.values())) == manifest["answer_keys_sha256"]
    roster = cpap_v12_dir / manifest["roster"]["path"]
    assert hashlib.sha256(roster.read_bytes()).hexdigest() == manifest["roster"]["sha256"]


def _value_ok(f: FieldDef, m: FieldMention) -> bool:
    v = m.value
    if f.type is FieldType.DATE:
        return isinstance(v, str) and dt.date.fromisoformat(v).isoformat() == v
    if f.type is FieldType.NUMBER:
        return isinstance(v, float)
    if f.type is FieldType.INTEGER:
        return isinstance(v, int)
    if f.type is FieldType.TEXT:
        return isinstance(v, str) and bool(v)
    if f.type is FieldType.CATEGORY:
        return v in f.categories and m.assertion is None
    return v in f.categories and m.assertion in f.assertions  # findings


def test_field_mentions_are_typed_and_point_at_page_text(
    keys: dict[str, CaseKey], fieldset: FieldSet
) -> None:
    for cid, k in keys.items():
        docs = {d.doc_id: d for d in k.documents}
        for m in k.field_mentions:
            f = fieldset.field(m.field_id)
            assert m.kind == "unusable" or _value_ok(f, m), (cid, m.field_id, m.value)
            assert docs[m.doc_id].doc_type in f.doc_types, (cid, m.field_id, m.doc_id)
            for loc in m.locations:
                assert docs[m.doc_id].pages[loc.page - 1][loc.start : loc.end] == loc.quote
            assert m.raw == m.locations[0].quote


def test_field_answers_follow_from_mentions(keys: dict[str, CaseKey], fieldset: FieldSet) -> None:
    order = [f.id for f in fieldset.fields]
    for cid, k in keys.items():
        assert [a.field_id for a in k.field_answers] == order, cid
        for a in k.field_answers:
            ms = [m for m in k.field_mentions if m.field_id == a.field_id and m.kind == "value"]
            unusable = any(
                m.field_id == a.field_id and m.kind == "unusable" for m in k.field_mentions
            )
            values = {f"{m.value}|{m.assertion}" if m.assertion else m.value for m in ms}
            assert set(a.values) == values, (cid, a.field_id)
            findings = fieldset.field(a.field_id).type is FieldType.FINDINGS
            if not values:
                expected = "unusable" if unusable else "not_found"
            else:
                expected = "found" if findings or len(values) == 1 else "conflicting"
            assert a.status == expected, (cid, a.field_id)


def test_criterion_spans_point_at_page_text(keys: dict[str, CaseKey]) -> None:
    for cid, k in keys.items():
        docs = {d.doc_id: d for d in k.documents}
        for c in k.criteria:
            for s in c.spans:
                assert s.page is not None
                assert docs[s.doc_id].pages[s.page - 1][s.start : s.end].strip(), (
                    cid,
                    c.criterion_id,
                )


def test_case_files_carry_no_labels(keys: dict[str, CaseKey], cpap_v12_dir: Path) -> None:
    for cid, k in keys.items():
        case_dir = cpap_v12_dir / "dataset" / "cases" / cid
        meta = json.loads((case_dir / "case.json").read_text())
        assert set(meta) == {
            "case_id",
            "dataset_version",
            "patient_id",
            "requested_service",
            "documents",
        }
        assert [(d["doc_id"], d["type"]) for d in meta["documents"]] == [
            (d.doc_id, d.doc_type) for d in k.documents
        ]
        assert sorted(p.name for p in case_dir.iterdir()) == sorted(
            ["case.json", *(d["file"] for d in meta["documents"])]
        )


def test_pdfs_match_page_text_and_rendering(keys: dict[str, CaseKey], cpap_v12_dir: Path) -> None:
    for cid, k in keys.items():
        for d in k.documents:
            pdf = pdfium.PdfDocument(
                str(cpap_v12_dir / "dataset" / "cases" / cid / f"{d.doc_id}.pdf")
            )
            try:
                assert len(pdf) == len(d.pages), (cid, d.doc_id)
                for i, page_text in enumerate(d.pages):
                    layer = pdf[i].get_textpage().get_text_range()
                    if d.rendering == "text_layer":
                        assert _norm(layer) == _norm(page_text), (cid, d.doc_id, i + 1)
                    else:
                        assert layer.strip() == "", (cid, d.doc_id, i + 1)
            finally:
                pdf.close()


def test_manifest_pdf_digest_and_scanned_share(
    keys: dict[str, CaseKey], cpap_v12_dir: Path
) -> None:
    data = cpap_v12_dir / "dataset"
    manifest = json.loads((data / "dataset-manifest.json").read_text())
    digest = hashlib.sha256()
    for pdf in sorted((data / "cases").rglob("*.pdf")):
        digest.update(pdf.relative_to(data).as_posix().encode() + b"\0" + pdf.read_bytes())
    assert digest.hexdigest() == manifest["pdf_sha256"]
    split = json.loads((data / "split-v3.json").read_text())
    for name in ("dev", "test"):
        docs = [d for cid in split[name] for d in keys[cid].documents]
        for doc_type in {d.doc_type for d in docs}:
            group = [d for d in docs if d.doc_type == doc_type]
            scanned = sum(d.rendering == "scanned" for d in group)
            assert scanned == round(manifest["scanned_share_target"] * len(group)), (name, doc_type)


def test_v12_checklist_binds_fields_and_reuses_v11_criteria(
    cpap_v12_dir: Path, cpap_pack_dir: Path, fieldset: FieldSet
) -> None:
    v12 = load_checklist(cpap_v12_dir / "checklist.json")
    v11 = load_checklist(cpap_pack_dir / "checklist.json")
    assert v12.checklist_version == "cpap-v1.2"
    strip = {"fields"}
    assert [c.model_dump(exclude=strip) for c in v12.criteria] == [
        c.model_dump(exclude=strip) for c in v11.criteria
    ]
    assert v12.case_logic == v11.case_logic and v12.exclusions == v11.exclusions
    assert set(v12.criterion("CPAP-03").params["qualifying_types"]) <= set(  # type: ignore[arg-type]
        fieldset.field("sleep_test_type").categories
    )
    p05 = v12.criterion("CPAP-05").params
    assert set(p05["symptoms"]) == set(fieldset.field("sleep_symptoms").categories)  # type: ignore[arg-type]
    assert set(p05["conditions"]) == set(fieldset.field("comorbid_conditions").categories)  # type: ignore[arg-type]
    for a, b in zip(
        sorted((cpap_v12_dir / "policies").iterdir()),
        sorted((cpap_pack_dir / "policies").iterdir()),
        strict=True,
    ):
        assert a.name == b.name and a.read_bytes() == b.read_bytes()


def test_unusable_mentions_match_the_profiles_labelled_unclear(keys: dict[str, CaseKey]) -> None:
    """ADR 027: the profiles whose evidence is mentioned without a usable value carry that gold."""
    expected = {
        "p01_undated": {"evaluation_visit_date"},
        "p02_ambiguous": {"test_ordering_physician"},
        "p06_ambiguous": {"recording_hours"},
        "p07_vague": {
            "hypopnea_airflow_reduction_pct",
            "hypopnea_min_duration_seconds",
            "hypopnea_desaturation_pct",
        },
        "p00_no_dx": {"osa_diagnosis"},
    }
    for cid, k in keys.items():
        got = {m.field_id for m in k.field_mentions if m.kind == "unusable"}
        assert got == expected.get(k.profile or "", set()), (cid, k.profile, got)
