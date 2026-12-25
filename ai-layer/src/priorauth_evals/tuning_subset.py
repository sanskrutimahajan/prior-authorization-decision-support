"""Fixed prompt-tuning subset: the first dev case of each profile by case ID (plan step 4).

Usage: uv run python -m priorauth_evals.tuning_subset --pack medicare/dme-mac/cpap/v1.2
Reads profiles from the dev answer keys only (evaluator side) and writes
evals/tuning/<pack>/subset-dev.json, which `run_extraction --cases-file` reads.
"""

from __future__ import annotations

import argparse
import json

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.schemas.answer_key import CaseKey


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    args = ap.parse_args()
    data = load_settings().pack_dir(args.pack) / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    first: dict[str, str] = {}
    for cid in sorted(split["dev"]):
        key = CaseKey.model_validate_json((data / "answer_keys" / f"{cid}.json").read_text("utf-8"))
        if key.profile is None:
            raise SystemExit(f"{cid}: answer key has no profile")
        first.setdefault(key.profile, cid)
    out = PROJECT_ROOT / "evals" / "tuning" / args.pack.replace("/", "-") / "subset-dev.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "rule": "first dev case of each profile by case ID (plan step 4, decision 7)",
        "dataset_version": split["dataset_version"],
        "split": "dev",
        "profiles": dict(sorted(first.items())),
        "cases": sorted(first.values()),
    }
    out.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(first)} cases)")


if __name__ == "__main__":
    main()
