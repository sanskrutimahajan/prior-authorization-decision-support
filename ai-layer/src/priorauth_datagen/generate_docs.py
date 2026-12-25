"""Generate a paged-document dataset (PDFs + field-level answer key) for a pack, from gen-2.0.

Usage:
  uv run python -m priorauth_datagen.generate_docs \\
      --pack medicare/dme-mac/cpap/v1.2 --split-from medicare/dme-mac/cpap/v1.1

Writes into <pack>/dataset/: cases/<case_id>/<doc_id>.pdf + case.json, answer_keys/<case_id>.json,
split-v3.json (same case membership as the source pack's frozen split) and dataset-manifest.json.
Refuses to overwrite an existing split unless --force (ADR 008).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import random
import shutil
from collections import Counter
from importlib.metadata import version

from priorauth.config import load_settings
from priorauth.policy.checklist import load_checklist
from priorauth.policy.fields import binding_errors, load_fieldset
from priorauth.schemas.answer_key import CaseKey
from priorauth_datagen.generate import keys_digest, plan_cases, sha256_file
from priorauth_datagen.generator2 import GENERATOR_VERSION, DraftCase, draft_case, finish_case
from priorauth_datagen.paged import GEOMETRIES, LaidOut, layout, render_scanned_pdf, render_text_pdf
from priorauth_datagen.roster import RosterPatient

DATASET_VERSION = "cpap-ds-v3.1"  # v3.1: gen-2.1 adds "unusable mention" gold (ADR 027); PDFs as v3
SPLIT_NAME = "split-v3"
SERVICE = "CPAP device for obstructive sleep apnea (E0601), initial"  # as in cpap-ds-v2


def assign_scanned(
    drafts: list[DraftCase], split: dict[str, list[str]], share: float, seed: int
) -> set[str]:
    """Exactly round(share * n) scanned documents per split and document type."""
    rng = random.Random(f"scan-assign:{seed}")
    case_split = {cid: name for name, ids in split.items() for cid in ids}
    groups: dict[tuple[str, str], list[str]] = {}
    for d in drafts:
        for doc in d.docs:
            groups.setdefault((case_split[d.case_id], doc.doc_type), []).append(
                f"{d.case_id}/{doc.doc_id}"
            )
    chosen: set[str] = set()
    for key in sorted(groups):
        ids = sorted(groups[key])
        chosen |= set(rng.sample(ids, round(share * len(ids))))
    return chosen


def fax_header(org: str, sent: dt.date, rng: random.Random) -> str:
    return (
        f"FAX FROM: {org}   TEL (555) 01{rng.randint(10, 99)}   "
        f"{sent:%m/%d/%Y} {rng.randint(7, 18):02d}:{rng.randint(0, 59):02d}   P.{{i}}/{{n}}"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True, help="pack path under packs/")
    ap.add_argument(
        "--split-from", required=True, help="pack whose frozen split membership to keep"
    )
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--scanned-share", type=float, default=0.3)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    settings = load_settings()
    pack_dir = settings.pack_dir(args.pack)
    data = pack_dir / "dataset"
    split_path = data / f"{SPLIT_NAME}.json"
    if split_path.exists() and not args.force:
        raise SystemExit(f"{split_path} is frozen; bump the dataset version instead (ADR 008)")
    checklist = load_checklist(pack_dir / "checklist.json")
    fieldset = load_fieldset(pack_dir / "extraction" / "fields.yaml")
    if errors := binding_errors(checklist, fieldset):
        raise SystemExit("checklist/field mismatch: " + "; ".join(errors))
    source_dir = settings.pack_dir(args.split_from) / "dataset"
    source_split = json.loads((source_dir / "split-v2.json").read_text(encoding="utf-8"))
    split = {name: source_split[name] for name in ("dev", "test")}
    roster_path = data / "roster-v1.json"
    roster = [RosterPatient.model_validate(p) for p in json.loads(roster_path.read_text())]

    drafts = [
        draft_case(p.case_id, p.num, p.patient, p.design, p.seed)
        for p in plan_cases(roster, args.seed)
    ]
    scanned = assign_scanned(drafts, split, args.scanned_share, args.seed)
    field_ids = [f.id for f in fieldset.fields]

    for sub in ("cases", "answer_keys"):
        shutil.rmtree(data / sub, ignore_errors=True)
        (data / sub).mkdir(parents=True)
    keys: list[CaseKey] = []
    counts: Counter[str] = Counter()
    pages: Counter[str] = Counter()
    for d in drafts:
        source_key = CaseKey.model_validate_json(
            (source_dir / "answer_keys" / f"{d.case_id}.json").read_text(encoding="utf-8")
        )
        case_dir = data / "cases" / d.case_id
        case_dir.mkdir()
        laid: dict[str, LaidOut] = {}
        rendering: dict[str, str] = {}
        for doc in d.docs:
            is_scan = f"{d.case_id}/{doc.doc_id}" in scanned
            art = random.Random(f"scan-art:{args.seed}:{doc.doc_id}")
            fax = (
                fax_header(d.fax_from[doc.doc_id], d.fax_date[doc.doc_id], art) if is_scan else None
            )
            laid[doc.doc_id] = layout(doc, GEOMETRIES[doc.geometry], fax_line=fax)
            path = case_dir / f"{doc.doc_id}.pdf"
            if is_scan:
                render_scanned_pdf(laid[doc.doc_id], path, art)
            else:
                render_text_pdf(laid[doc.doc_id], path)
            rendering[doc.doc_id] = "scanned" if is_scan else "text_layer"
            counts[f"{doc.doc_type}|{rendering[doc.doc_id]}"] += 1
            pages[f"{len(laid[doc.doc_id].page_texts)}"] += 1
        key = finish_case(d, laid, rendering, checklist.case_logic, field_ids)
        same_case = key.profile == source_key.profile and [
            (c.criterion_id, c.expected) for c in key.criteria
        ] == [(c.criterion_id, c.expected) for c in source_key.criteria]
        if not same_case or key.expected_result is not source_key.expected_result:
            raise SystemExit(f"{d.case_id}: labels differ from {args.split_from}; refusing")
        meta = {
            "case_id": d.case_id,
            "dataset_version": DATASET_VERSION,
            "patient_id": d.patient_id,
            "requested_service": SERVICE,
            "documents": [
                {"doc_id": doc.doc_id, "file": f"{doc.doc_id}.pdf", "type": doc.doc_type}
                for doc in d.docs
            ],
        }
        (case_dir / "case.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        (data / "answer_keys" / f"{d.case_id}.json").write_text(
            key.model_dump_json(indent=2, exclude_unset=True) + "\n", encoding="utf-8"
        )
        keys.append(key)

    by_id = {k.case_id: k for k in keys}
    split_doc = {
        "dataset_version": DATASET_VERSION,
        "frozen": dt.date.today().isoformat(),
        "split_version": SPLIT_NAME,
        "membership_from": f"{args.split_from}/dataset/split-v2.json",
        **split,
        "answer_key_sha256": {
            name: keys_digest([by_id[c] for c in ids]) for name, ids in split.items()
        },
    }
    split_path.write_text(json.dumps(split_doc, indent=2) + "\n", encoding="utf-8")
    pdf_digest = hashlib.sha256()
    for pdf in sorted((data / "cases").rglob("*.pdf")):
        pdf_digest.update(pdf.relative_to(data).as_posix().encode() + b"\0" + pdf.read_bytes())
    manifest = {
        "dataset_version": DATASET_VERSION,
        "generator_version": GENERATOR_VERSION,
        "checklist_version": checklist.checklist_version,
        "fieldset_version": fieldset.fieldset_version,
        "seed": args.seed,
        "cases": len(keys),
        "documents": sum(counts.values()),
        "documents_by_type_and_rendering": dict(sorted(counts.items())),
        "documents_by_page_count": dict(sorted(pages.items())),
        "scanned_share_target": args.scanned_share,
        "roster": {"path": "dataset/roster-v1.json", "sha256": sha256_file(roster_path)},
        "pdf_sha256": pdf_digest.hexdigest(),
        "answer_keys_sha256": keys_digest(keys),
        "libraries": {lib: version(lib) for lib in ("reportlab", "pypdfium2", "pillow")},
    }
    (data / "dataset-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", "utf-8")
    print(f"{len(keys)} cases, {sum(counts.values())} documents ({len(scanned)} scanned)")


if __name__ == "__main__":
    main()
