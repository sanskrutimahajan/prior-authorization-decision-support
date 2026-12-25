"""Render cases with their answer key for hand review (writes a Markdown sheet).

Usage: uv run python -m priorauth_datagen.spotcheck --split dev --n 12
Samples one case per profile (dev split only by default, so test cases stay unseen).
Why it is kept next to spotcheck_docs: it writes the committed v1.1 sheet (spotcheck-v2.md,
criterion spans); spotcheck_docs writes the v1.2 sheet (spotcheck-v3.md, documents and fields).
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from priorauth.schemas.answer_key import CaseKey
from priorauth_datagen.paths import DATASET, SPLIT_PATH

DATA = DATASET


def render(case_id: str) -> str:
    key = CaseKey.model_validate_json((DATA / "answer_keys" / f"{case_id}.json").read_text())
    docs = {p.stem: p.read_text() for p in sorted((DATA / "cases" / case_id).glob("*.txt"))}
    out = [f"## {case_id} — profile `{key.profile}` — expected {key.expected_result.value}", ""]
    out.append("| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |")
    out.append("|---|---|---|---|---|---|")
    for c in key.criteria:
        quotes = " / ".join(
            f"`{docs[s.doc_id][s.start : s.end]}`".replace("|", "\\|") for s in c.spans
        )
        hard = ", ".join(c.hard_cases)
        out.append(
            f"| {c.criterion_id} | {c.expected.value} | {c.planting} | {hard} | {quotes} | |"
        )
    for doc_id, text in docs.items():
        out += [
            "",
            f"<details><summary>{doc_id}</summary>",
            "",
            "```",
            text.rstrip(),
            "```",
            "",
            "</details>",
        ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=DATA / "spotcheck-v2.md")
    args = ap.parse_args()
    split = json.loads(SPLIT_PATH.read_text())[args.split]
    by_profile: dict[str, str] = {}
    rng = random.Random(args.seed)
    for cid in rng.sample(split, len(split)):
        key = json.loads((DATA / "answer_keys" / f"{cid}.json").read_text())
        by_profile.setdefault(key["profile"], cid)
    chosen = sorted(rng.sample(sorted(by_profile.values()), min(args.n, len(by_profile))))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# Spot-check sheet ({args.split}, {len(chosen)} cases, seed {args.seed})\n\n"
        "Fill the last column by hand: does the document text support the expected label?\n\n"
    )
    args.out.write_text(header + "\n".join(render(c) for c in chosen), encoding="utf-8")
    print(f"wrote {args.out} ({', '.join(chosen)})")


if __name__ == "__main__":
    main()
