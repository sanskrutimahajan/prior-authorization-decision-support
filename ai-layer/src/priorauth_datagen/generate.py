"""Generate the CPAP dataset: documents, answer keys, frozen dev/test split and a manifest.

Usage: uv run python -m priorauth_datagen.generate [--seed 20261119]
Writes into the default pack's dataset/ folder: cases/<case_id>/*.txt,
answer_keys/<case_id>.json, split-v2.json and dataset-manifest.json.
Refuses to overwrite an existing frozen split unless --force.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from priorauth.config import PROJECT_ROOT
from priorauth.policy.checklist import load_checklist
from priorauth.schemas.answer_key import CaseKey
from priorauth_datagen.generator import (
    GENERATOR_VERSION,
    Design,
    HardCase,
    build_case,
    plan_designs,
)
from priorauth_datagen.paths import CHECKLIST_PATH, DATASET, PACK_DIR, ROSTER_PATH, SPLIT_PATH
from priorauth_datagen.roster import RosterPatient

DATASET_VERSION = "cpap-ds-v2"  # v2: gen-1.1 relabel; v1 was never committed or test-scored
DATA = DATASET
__all__ = ["SPLIT_PATH", "keys_digest"]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def keys_digest(keys: list[CaseKey]) -> str:
    h = hashlib.sha256()
    for k in sorted(keys, key=lambda k: k.case_id):
        # exclude_unset: fields added after a dataset was frozen do not change its hash
        h.update(k.model_dump_json(exclude_unset=True).encode("utf-8"))
    return h.hexdigest()


def split_cases(keys: list[CaseKey], rng: random.Random) -> dict[str, list[str]]:
    """Stratify by profile and messy formatting; odd-sized strata alternate their extra case."""
    by_profile: dict[str, list[str]] = defaultdict(list)
    for k in keys:
        messy = any(HardCase.MESSY_FORMAT in c.hard_cases for c in k.criteria)
        by_profile[f"{k.profile}|messy={messy}"].append(k.case_id)
    split: dict[str, list[str]] = {"dev": [], "test": []}
    extra_to = {"messy=True": "dev", "messy=False": "test"}  # alternate per format group
    for profile in sorted(by_profile):
        group = profile.split("|")[1]
        ids = sorted(by_profile[profile])
        rng.shuffle(ids)
        half = len(ids) // 2
        split["dev"] += ids[:half]
        split["test"] += ids[half : 2 * half]
        if len(ids) % 2:
            split[extra_to[group]].append(ids[-1])
            extra_to[group] = "test" if extra_to[group] == "dev" else "dev"
    return {name: sorted(ids) for name, ids in split.items()}


@dataclass(frozen=True)
class CasePlan:
    case_id: str
    num: int
    patient: RosterPatient
    design: Design
    seed: int


def plan_cases(roster: list[RosterPatient], seed: int) -> list[CasePlan]:
    """Case IDs, patients, designs and per-case seeds; shared by every generator version."""
    rng = random.Random(seed)
    designs = plan_designs(rng)
    patients = rng.sample(roster, len(designs))
    return [
        CasePlan(f"cpap_{i:03d}", i, patient, design, seed * 1000 + i)
        for i, (design, patient) in enumerate(zip(designs, patients, strict=True), start=1)
    ]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--roster", type=Path, default=ROSTER_PATH)
    ap.add_argument("--force", action="store_true", help="overwrite an existing frozen split")
    args = ap.parse_args()

    split_path = SPLIT_PATH
    if split_path.exists() and not args.force:
        raise SystemExit(f"{split_path} is frozen; bump the dataset version instead (ADR 008)")

    checklist = load_checklist(CHECKLIST_PATH)
    roster = [
        RosterPatient.model_validate(p) for p in json.loads(args.roster.read_text(encoding="utf-8"))
    ]
    plans = plan_cases(roster, args.seed)

    for sub in ("cases", "answer_keys"):
        shutil.rmtree(DATA / sub, ignore_errors=True)
        (DATA / sub).mkdir(parents=True)

    keys: list[CaseKey] = []
    for plan in plans:
        case_id, i, patient, design = plan.case_id, plan.num, plan.patient, plan.design
        docs, key = build_case(
            case_id, i, patient, design, seed=plan.seed, case_logic=checklist.case_logic
        )
        case_dir = DATA / "cases" / case_id
        case_dir.mkdir()
        for doc_id, text in docs.items():
            (case_dir / f"{doc_id}.txt").write_text(text, encoding="utf-8")
        meta = {
            "case_id": case_id,
            "dataset_version": DATASET_VERSION,
            "patient_id": patient.patient_id,
            "requested_service": "CPAP device for obstructive sleep apnea (E0601), initial",
            "documents": sorted(docs),
        }
        (case_dir / "case.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        (DATA / "answer_keys" / f"{case_id}.json").write_text(
            key.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
        keys.append(key)

    split = split_cases(keys, random.Random(args.seed + 1))
    by_id = {k.case_id: k for k in keys}
    split_doc = {
        "dataset_version": DATASET_VERSION,
        "frozen": "2026-11-19",
        "split_version": SPLIT_PATH.stem,
        "seed": args.seed + 1,
        **split,
        "answer_key_sha256": {
            name: keys_digest([by_id[c] for c in ids]) for name, ids in split.items()
        },
    }
    split_path.parent.mkdir(parents=True, exist_ok=True)
    split_path.write_text(json.dumps(split_doc, indent=2) + "\n", encoding="utf-8")

    synthea_jar = PROJECT_ROOT / "tools" / "synthea-with-dependencies.jar"
    manifest = {
        "dataset_version": DATASET_VERSION,
        "generator_version": GENERATOR_VERSION,
        "checklist_version": checklist.checklist_version,
        "seed": args.seed,
        "cases": len(keys),
        "roster": {
            "path": args.roster.resolve().relative_to(PACK_DIR).as_posix(),
            "sha256": sha256_file(args.roster),
        },
        "synthea": {
            "jar_sha256": sha256_file(synthea_jar) if synthea_jar.exists() else None,
            "build": "master-branch-latest, Build-Version bd8a52b (2026-10-21)",
            "command": "java -jar synthea-with-dependencies.jar -s 20261119 -cs 20261119 -p 260 "
            "-a 30-75 --exporter.years_of_history 5 --generate.only_alive_patients true "
            "Massachusetts (FHIR R4 only)",
        },
        "answer_keys_sha256": keys_digest(keys),
    }
    (DATA / "dataset-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{len(keys)} cases: dev {len(split['dev'])}, test {len(split['test'])}")


if __name__ == "__main__":
    main()
