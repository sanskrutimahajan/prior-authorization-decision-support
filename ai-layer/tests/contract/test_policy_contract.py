"""Contracts on committed data: checklist, snapshots, settings."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from priorauth.config import load_settings
from priorauth.schemas.policy import Checklist

pytestmark = pytest.mark.contract


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_settings_load_and_point_at_existing_pack(cpap_pack_dir: Path) -> None:
    s = load_settings()
    assert s.checklist_path().is_file()
    assert s.pack_dir() == cpap_pack_dir
    assert s.llm.temperature == 0.0


def test_snapshot_hashes_match_manifest(cpap_pack_dir: Path) -> None:
    snap_dir = cpap_pack_dir / "policies"
    manifest = json.loads((snap_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["snapshots"]
    for entry in manifest["snapshots"]:
        digest = hashlib.sha256((snap_dir / entry["file"]).read_bytes()).hexdigest()
        assert digest == entry["sha256"], entry["file"]


def test_confirmed_sentences_are_verbatim_in_snapshots(
    cpap_checklist: Checklist, cpap_pack_dir: Path
) -> None:
    snapshots = {
        d.doc: _norm((cpap_pack_dir / d.snapshot).read_text(encoding="utf-8"))
        for d in cpap_checklist.policy_documents
        if d.snapshot
    }
    for c in cpap_checklist.criteria:
        for s in c.sources:
            if s.status == "confirmed":
                assert s.doc in snapshots, f"{c.id}: {s.doc} confirmed but has no snapshot"
                assert s.sentence and _norm(s.sentence) in snapshots[s.doc], f"{c.id} {s.section}"


def test_cpap_v11_shape(cpap_checklist: Checklist) -> None:
    assert cpap_checklist.checklist_version == "cpap-v1.1"
    assert [c.id for c in cpap_checklist.criteria] == [f"CPAP-0{i}" for i in range(8)]
    # Only CPAP-01 waits on LCD L33718.
    assert [c.id for c in cpap_checklist.criteria if not c.confirmed] == ["CPAP-01"]
    excluded = {e.policy_ref.section for e in cpap_checklist.exclusions}
    assert excluded == {"B.1", "B.2", "B.8"}


def test_v12_fields_are_bound_to_criteria(cpap_v12_dir: Path) -> None:
    from priorauth.policy.checklist import load_checklist
    from priorauth.policy.fields import binding_errors, load_fieldset

    checklist = load_checklist(cpap_v12_dir / "checklist.json")
    fieldset = load_fieldset(cpap_v12_dir / "extraction" / "fields.yaml")
    assert binding_errors(checklist, fieldset) == []
