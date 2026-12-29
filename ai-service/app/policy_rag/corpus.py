"""The policy corpus in `policies/`: stored texts, their manifest and the labelled criteria.

`policies/manifest.json` lists every stored policy text with its source and SHA-256 (a policy
snapshot: adapted from ai-layer ADR-002). `check_corpus` is the contract the tests run:
- every listed file exists and still matches its hash, and every `.txt` under `policies/` is
  listed;
- every synthetic policy says it is fictional;
- every labelled criterion in `policies/criteria.json` cites a listed document, and its quote is
  found verbatim in the cited section (only runs of whitespace may differ); its optional
  `qualifier` is found verbatim in its quote;
- every known gap (a rule the criterion types cannot model) cites a listed document, and its quote
  is found verbatim in the cited section.

Sections are the `## ` headings of a stored text; text before the first heading belongs to the
section named "" (the header).

    uv run python -m app.policy_rag.corpus check
    uv run python -m app.policy_rag.corpus hash ../policies/synthetic/demo-payer-a_lesi_v1.txt
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

POLICIES = Path(__file__).resolve().parents[3] / "policies"
FICTIONAL_MARKER = "FICTIONAL DEMONSTRATION POLICY"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sections(text: str) -> dict[str, str]:
    """Section heading -> section text (the heading line itself excluded)."""
    found: dict[str, list[str]] = {"": []}
    current = ""
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            found.setdefault(current, [])
        else:
            found[current].append(line)
    return {name: "\n".join(lines) for name, lines in found.items()}


def contains_quote(haystack: str, quote: str) -> bool:
    """`quote` appears in `haystack`; only runs of whitespace may differ."""
    tokens = quote.split()
    return bool(tokens) and re.search(r"\s+".join(map(re.escape, tokens)), haystack) is not None


def load_json(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def check_corpus(root: Path = POLICIES) -> list[str]:
    """Problems found in the corpus; empty when the contract holds."""
    problems: list[str] = []
    manifest = load_json(root / "manifest.json")
    docs = {d["doc_id"]: d for d in manifest["documents"]}
    texts: dict[str, str] = {}
    for doc_id, doc in docs.items():
        path = root / doc["path"]
        if not path.exists():
            problems.append(f"{doc_id}: {doc['path']} is missing")
            continue
        text = path.read_text(encoding="utf-8")
        texts[doc_id] = text
        if sha256_text(text) != doc["sha256"]:
            problems.append(f"{doc_id}: text no longer matches its SHA-256")
        if doc["source"] == "synthetic" and FICTIONAL_MARKER not in text:
            problems.append(f"{doc_id}: synthetic policy does not say it is fictional")
    listed = {d["path"] for d in docs.values()}
    for path in sorted(root.rglob("*.txt")):
        if path.relative_to(root).as_posix() not in listed:
            problems.append(f"{path.relative_to(root).as_posix()} is not in manifest.json")

    labels = load_json(root / "criteria.json")
    criteria = labels["criteria"]
    for doc_id, items in criteria.items():
        if doc_id not in texts:
            problems.append(f"criteria cite {doc_id}, which is not a stored document")
            continue
        by_section = sections(texts[doc_id])
        for c in items:
            section = by_section.get(c["section"])
            if section is None:
                problems.append(f"{doc_id}/{c['name']}: no section {c['section']!r}")
            elif not contains_quote(section, c["quote"]):
                problems.append(f"{doc_id}/{c['name']}: quote not found in {c['section']!r}")
            qualifier = c.get("qualifier")
            if qualifier is not None and not contains_quote(c["quote"], qualifier):
                problems.append(f"{doc_id}/{c['name']}: qualifier not found in its quote")
    for doc_id, gaps in labels.get("known_gaps", {}).items():
        if doc_id not in texts:
            problems.append(f"known gaps cite {doc_id}, which is not a stored document")
            continue
        by_section = sections(texts[doc_id])
        for g in gaps:
            section = by_section.get(g["section"])
            if section is None or not contains_quote(section, g["quote"]):
                problems.append(f"{doc_id}/{g['id']}: gap quote not found in {g['section']!r}")
    return problems


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Check the policy corpus or hash a text.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="run the corpus contract")
    h = sub.add_parser("hash", help="print the SHA-256 of a stored text")
    h.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.command == "hash":
        print(sha256_text(args.path.read_text(encoding="utf-8")))
        return
    problems = check_corpus()
    for p in problems:
        print(f"FAIL: {p}")
    print("corpus contract: " + ("failed" if problems else "passed"))
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
