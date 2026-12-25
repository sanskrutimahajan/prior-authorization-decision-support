"""Hand-review sheet for a paged-document dataset: page text, field gold and criterion labels.

Usage: uv run python -m priorauth_datagen.spotcheck_docs --pack medicare/dme-mac/cpap/v1.2
Samples one dev case per profile (test cases stay unseen) and writes dataset/spotcheck-v3.md.
"""

from __future__ import annotations

import argparse
import json
import random

from priorauth.config import load_settings
from priorauth.schemas.answer_key import CaseKey


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def render(key: CaseKey) -> str:
    out = [f"## {key.case_id}: profile `{key.profile}`, expected {key.expected_result.value}", ""]
    out.append("| Criterion | Expected | Planting | Hard cases |")
    out.append("|---|---|---|---|")
    for c in key.criteria:
        out.append(
            f"| {c.criterion_id} | {c.expected.value} | {c.planting} | {', '.join(c.hard_cases)} |"
        )
    out += ["", "| Field | Status | Values | Label OK? |", "|---|---|---|---|"]
    for a in key.field_answers:
        out.append(f"| {a.field_id} | {a.status} | {_cell(', '.join(map(str, a.values)))} | |")
    out += ["", "| Field | Document | Value | Page | Quote |", "|---|---|---|---|---|"]
    for m in key.field_mentions:
        if m.field_id == "birth_date":
            continue
        if m.kind == "unusable":
            value = "(mentioned, no usable value)"
        else:
            value = f"{m.value} ({m.assertion})" if m.assertion else str(m.value)
        loc = m.locations[0]
        out.append(
            f"| {m.field_id} | {m.doc_id} | {_cell(value)} | {loc.page} | `{_cell(loc.quote)}` |"
        )
    for d in key.documents:
        out += ["", f"### {d.doc_id} ({d.doc_type}, {d.rendering}, {len(d.pages)} page(s))", ""]
        for i, page in enumerate(d.pages, start=1):
            out += [f"Page {i}:", "", "```text", page, "```"]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    data = load_settings().pack_dir(args.pack) / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    keys = [
        CaseKey.model_validate_json((data / "answer_keys" / f"{cid}.json").read_text("utf-8"))
        for cid in split["dev"]
    ]
    rng = random.Random(args.seed)
    by_profile: dict[str, list[CaseKey]] = {}
    for k in keys:
        by_profile.setdefault(k.profile or "", []).append(k)
    sample = [rng.choice(sorted(v, key=lambda k: k.case_id)) for _, v in sorted(by_profile.items())]
    header = [
        f"# Spot-check sheet: {split['dataset_version']} (dev split only)",
        "",
        "One dev case per profile. For each case, check that every field value and status matches",
        "the page text, and that the criterion labels follow from it. Mark disagreements in",
        '"Label OK?". Birth-date mentions are omitted from the quote table (they are in every',
        "header).",
        "",
    ]
    out = data / "spotcheck-v3.md"
    out.write_text("\n".join(header) + "\n".join(render(k) for k in sample), encoding="utf-8")
    print(f"wrote {out} ({len(sample)} cases)")


if __name__ == "__main__":
    main()
