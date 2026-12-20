"""Load cases, documents and answer keys for one split."""

from __future__ import annotations

import json
from dataclasses import dataclass

from priorauth.schemas.answer_key import CaseKey
from priorauth_datagen.paths import DATASET, SPLIT_PATH

DATA = DATASET


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    documents: dict[str, str]
    key: CaseKey


def split_info() -> dict[str, object]:
    info: dict[str, object] = json.loads(SPLIT_PATH.read_text())
    return info


def load_split(name: str) -> list[EvalCase]:
    ids = split_info()[name]
    assert isinstance(ids, list)
    cases = []
    for cid in ids:
        docs = {p.stem: p.read_text(encoding="utf-8") for p in (DATA / "cases" / cid).glob("*.txt")}
        key = CaseKey.model_validate_json((DATA / "answer_keys" / f"{cid}.json").read_text())
        cases.append(EvalCase(cid, docs, key))
    return cases
