"""Contracts on the committed dataset: answer keys, offsets, frozen split and hashes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from priorauth.rules.case_logic import decide_case
from priorauth.schemas.answer_key import CaseKey
from priorauth.schemas.policy import Checklist
from priorauth_datagen.generate import SPLIT_PATH, keys_digest

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def keys(cpap_pack_dir: Path) -> dict[str, CaseKey]:
    out = {}
    for p in sorted((cpap_pack_dir / "dataset" / "answer_keys").glob("*.json")):
        k = CaseKey.model_validate_json(p.read_text(encoding="utf-8"))
        out[k.case_id] = k
    return out


def test_split_is_disjoint_complete_and_hash_frozen(
    keys: dict[str, CaseKey], cpap_pack_dir: Path
) -> None:
    split = json.loads(SPLIT_PATH.read_text())
    dev, test = set(split["dev"]), set(split["test"])
    assert not dev & test and dev | test == set(keys)
    for name in ("dev", "test"):
        assert keys_digest([keys[c] for c in split[name]]) == split["answer_key_sha256"][name]
    manifest = json.loads((cpap_pack_dir / "dataset" / "dataset-manifest.json").read_text())
    assert keys_digest(list(keys.values())) == manifest["answer_keys_sha256"]
    roster = cpap_pack_dir / manifest["roster"]["path"]
    assert hashlib.sha256(roster.read_bytes()).hexdigest() == manifest["roster"]["sha256"]


def test_spans_point_at_text_and_results_follow_rules(
    keys: dict[str, CaseKey], cpap_pack_dir: Path, cpap_checklist: Checklist
) -> None:
    for cid, key in keys.items():
        case_dir = cpap_pack_dir / "dataset" / "cases" / cid
        docs = {p.stem: p.read_text(encoding="utf-8") for p in case_dir.glob("*.txt")}
        meta = json.loads((case_dir / "case.json").read_text())
        assert sorted(docs) == meta["documents"]
        for c in key.criteria:
            for s in c.spans:
                assert s.end <= len(docs[s.doc_id]), (cid, c.criterion_id)
                assert docs[s.doc_id][s.start : s.end].strip(), (cid, c.criterion_id)
        verdicts = {c.criterion_id: c.expected for c in key.criteria}
        assert decide_case(cpap_checklist.case_logic, verdicts)[0] is key.expected_result


def test_case_documents_carry_no_labels(cpap_pack_dir: Path) -> None:
    for meta_path in (cpap_pack_dir / "dataset" / "cases").glob("*/case.json"):
        meta = json.loads(meta_path.read_text())
        assert set(meta) == {
            "case_id",
            "dataset_version",
            "patient_id",
            "requested_service",
            "documents",
        }
