"""Criteria extraction scored against the hand labels (Phase 2, tasks 4 and 7).

Prompt iteration uses dev only; reported results use test only. The test split (Payer C knee MRI,
Payer D v1 and v2, and the CMS LCD) is run once (`--split test`; a second run needs --force),
against targets committed first in `evals/targets.yaml` (milestone `phase2_criteria`), which
apply to the synthetic test policies; the CMS LCD is reported separately, without a target.
`evals/datasets/criteria/splits.json` names the dev and test policies and
holds a SHA-256 of each split's labels in `policies/criteria.json`; a run stops if the labels
changed since the split was frozen (`freeze` records them again, for example after a label review).

For each dev policy the run calls `extract_criteria` with the policy's payer, on its effective
date, through the same response cache and call/token caps as `evals.run_eval`, then compares the
criteria with the labels by name:
- precision: extracted criteria whose name is labelled, over extracted criteria
- recall: labelled criteria that were extracted, over labelled criteria
- threshold: matched min_number criteria with the labelled threshold and unit
- citation: matched criteria whose cited chunk contains the labelled quote
- group: matched criteria where both or neither are in an OR group
- qualifier captured: matched criteria with a labelled qualifier whose extracted qualifier contains
  it (case and runs of whitespace ignored); reported, never gated on
Dev numbers are tuning numbers, not reported results. The label hashes cover each policy's
criteria and known gaps.

    uv run python -m evals.run_criteria run --prompt criteria_v2 --max-calls 12
    uv run python -m evals.run_criteria run --split test --max-calls 12
    uv run python -m evals.run_criteria freeze --frozen-on 2026-12-27
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from app.config import SERVICE_ROOT, get_settings
from app.extraction.prompts import load_prompt
from app.llm import make_model
from app.policy_rag.corpus import POLICIES, contains_quote, load_json
from app.policy_rag.criteria import (
    CMS,
    CRITERIA_PROMPT_VERSION,
    CriteriaResult,
    extract_criteria,
)
from app.policy_rag.index import AzureSearchBackend, OpenAIEmbedder
from evals.run_eval import (
    TARGETS,
    GuardedCachedModel,
    git_commit,
    milestone_targets,
    model_identity,
    slug,
)

SPLITS = SERVICE_ROOT / "evals" / "datasets" / "criteria" / "splits.json"
RESULTS = SERVICE_ROOT / "evals" / "results" / "criteria"
CACHE = SERVICE_ROOT / "evals" / ".cache" / "llm"
MILESTONE = "phase2_criteria"
DIAGNOSES = {"lumbar_esi": "lumbar radiculopathy", "knee_mri": "knee pain"}


class LabelsChanged(RuntimeError):
    """The labels no longer match the frozen split."""


def labels_sha256(labels: dict[str, Any], doc_ids: list[str]) -> str:
    """SHA-256 of the named policies' criteria and known gaps (`labels` is criteria.json)."""
    payload = json.dumps(
        {
            d: {
                "criteria": labels["criteria"][d],
                "known_gaps": labels.get("known_gaps", {}).get(d),
            }
            for d in doc_ids
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def split_policies(
    split: str = "dev", splits_path: Path = SPLITS, root: Path = POLICIES
) -> tuple[list[str], dict[str, Any]]:
    """The split's doc ids and all labels; `LabelsChanged` if its labels changed since freezing."""
    splits = load_json(splits_path)
    labels: dict[str, Any] = load_json(root / "criteria.json")
    ids: list[str] = splits["splits"][split]
    if labels_sha256(labels, ids) != splits["labels_sha256"][split]:
        raise LabelsChanged(
            f"{split} labels changed since the split was frozen; run `freeze` again"
        )
    criteria: dict[str, Any] = labels["criteria"]
    return ids, criteria


def dev_policies(
    splits_path: Path = SPLITS, root: Path = POLICIES
) -> tuple[list[str], dict[str, Any]]:
    """The dev doc ids and all labels; `LabelsChanged` if the dev labels changed since freezing."""
    return split_policies("dev", splits_path, root)


def freeze(frozen_on: str, splits_path: Path = SPLITS, root: Path = POLICIES) -> None:
    splits = load_json(splits_path)
    labels = load_json(root / "criteria.json")
    splits["frozen_on"] = frozen_on
    splits["labels_sha256"] = {
        name: labels_sha256(labels, ids) for name, ids in splits["splits"].items()
    }
    splits_path.write_text(json.dumps(splits, indent=2) + "\n", encoding="utf-8")


def score(result: CriteriaResult, labels: list[dict[str, Any]], chunk_text: dict[str, str]) -> Any:
    """Counts for one policy (module docstring) and a row per labelled or extracted name."""
    got = {c.name: c for c in result.criteria}
    want = {lab["name"]: lab for lab in labels}
    matched = [n for n in want if n in got]
    thresholds = [n for n in matched if want[n]["type"] == "min_number"]
    rows = []
    for name in list(want) + [n for n in got if n not in want]:
        lab, c = want.get(name), got.get(name)
        row: dict[str, Any] = {
            "name": name,
            "labelled": lab is not None,
            "extracted": c is not None,
        }
        if lab and c:
            row["threshold_ok"] = (
                c.threshold == lab["threshold"] and c.unit == lab["unit"]
                if lab["type"] == "min_number"
                else c.type == "boolean"
            )
            row["citation_ok"] = contains_quote(chunk_text[c.citation.chunk_id], lab["quote"])
            row["group_ok"] = (c.any_of_group is None) == (lab.get("any_of_group") is None)
            if lab.get("qualifier"):
                row["qualifier_ok"] = _norm(lab["qualifier"]) in _norm(c.qualifier or "")
        if c:
            row["extracted_qualifier"] = c.qualifier
            row["extracted_threshold"] = c.threshold
            row["extracted_unit"] = c.unit
            row["chunk_id"] = c.citation.chunk_id
        rows.append(row)
    counts = {
        "labelled": len(want),
        "extracted": len(got),
        "matched": len(matched),
        "threshold_total": len(thresholds),
        "threshold_ok": sum(
            got[n].threshold == want[n]["threshold"] and got[n].unit == want[n]["unit"]
            for n in thresholds
        ),
        "citation_ok": sum(r.get("citation_ok", False) for r in rows),
        "group_ok": sum(r.get("group_ok", False) for r in rows),
        "qualifier_total": sum("qualifier_ok" in r for r in rows),
        "qualifier_captured": sum(r.get("qualifier_ok", False) for r in rows),
    }
    return counts, rows


def _norm(text: str) -> str:
    return " ".join(text.casefold().split())


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def summarize(per_doc: dict[str, dict[str, int]]) -> dict[str, Any]:
    total = {k: sum(d[k] for d in per_doc.values()) for k in next(iter(per_doc.values()))}
    return {
        **total,
        "precision": _ratio(total["matched"], total["extracted"]),
        "recall": _ratio(total["matched"], total["labelled"]),
        "threshold_accuracy": _ratio(total["threshold_ok"], total["threshold_total"]),
        "citation_accuracy": _ratio(total["citation_ok"], total["matched"]),
        "group_agreement": _ratio(total["group_ok"], total["matched"]),
        "qualifier_captured_rate": _ratio(total["qualifier_captured"], total["qualifier_total"]),
    }


def _markdown(record: dict[str, Any]) -> str:
    s = record["summary"]
    lines = [
        f"# Criteria extraction, {record['split']}: {record['prompt']['version']} x "
        f"{record['deployment']}",
        "",
        f"Run on {record['date']} (commit {record['git']['sha']}). "
        + (
            "Dev policies only; tuning numbers, not reported results. "
            if record["split"] == "dev"
            else "Test split, run once; all four policies below, targets on the synthetic ones. "
        )
        + "Cost: "
        f"${record['cost_usd']:.6f} ({record['calls']} model calls, "
        f"{record['cache_hits']} cached).",
        "",
        "| metric | value |",
        "|---|---|",
        f"| precision | {s['precision']} ({s['matched']}/{s['extracted']}) |",
        f"| recall | {s['recall']} ({s['matched']}/{s['labelled']}) |",
        f"| threshold accuracy | {s['threshold_accuracy']} "
        f"({s['threshold_ok']}/{s['threshold_total']}) |",
        f"| citation accuracy | {s['citation_accuracy']} ({s['citation_ok']}/{s['matched']}) |",
        f"| OR-group agreement | {s['group_agreement']} ({s['group_ok']}/{s['matched']}) |",
        f"| qualifier captured (reported, not gated) | {s['qualifier_captured_rate']} "
        f"({s['qualifier_captured']}/{s['qualifier_total']}) |",
        "",
    ]
    if record.get("targets"):
        syn = record["summary_synthetic"]
        lines += [
            "Synthetic test policies only ("
            + ", ".join(record["targets"]["applies_to"])
            + f"): precision {syn['precision']}, recall {syn['recall']}, "
            f"threshold {syn['threshold_accuracy']}, citation {syn['citation_accuracy']}.",
            "",
        ]
        lines += [
            f"- Target {t['metric']} >= {t['min']}: {t['value']}, "
            f"{'met' if t['met'] else 'NOT met'}."
            for t in record["targets"]["results"]
        ]
        lines.append("")
    for doc_id, doc in record["policies"].items():
        lines += [
            f"## {doc_id}",
            "",
            "| name | labelled | extracted | threshold | citation | group | qualifier |",
            "|---|---|---|---|---|---|---|",
        ]
        for r in doc["rows"]:

            def mark(key: str, row: dict[str, Any] = r) -> str:
                value = row.get(key)
                return "" if value is None else ("ok" if value else "**wrong**")

            got = ""
            if r["extracted"]:
                got = "yes" + (
                    f" ({r['extracted_threshold']:g} {r['extracted_unit']})"
                    if r["extracted_threshold"] is not None
                    else ""
                )
            lines.append(
                f"| {r['name']} | {'yes' if r['labelled'] else '**no**'} | {got or '**no**'} | "
                f"{mark('threshold_ok')} | {mark('citation_ok')} | {mark('group_ok')} | "
                f"{mark('qualifier_ok')} |"
            )
        if doc["issues"]:
            dropped = ", ".join(f"{i['code']} ({i['name']})" for i in doc["issues"])
            lines += ["", f"Dropped: {dropped}"]
        if doc["unmapped"]:
            lines += ["", "Not mapped: " + "; ".join(u["summary"] for u in doc["unmapped"])]
        lines.append("")
    return "\n".join(lines)


def run(
    max_calls: int,
    max_tokens: int,
    prompt_version: str = CRITERIA_PROMPT_VERSION,
    results_dir: Path = RESULTS,
    split: str = "dev",
    force: bool = False,
    targets_file: Path = TARGETS,
) -> dict[str, Any]:
    targets = milestone_targets(targets_file, MILESTONE) if split == "test" else None
    if split == "test" and any(results_dir.glob("*_test.json")) and not force:
        raise SystemExit("the test split has been run already; a second run needs --force")
    settings = get_settings()
    dev, labels = split_policies(split)
    manifest = {d["doc_id"]: d for d in load_json(POLICIES / "manifest.json")["documents"]}
    prompt = load_prompt(settings.prompts_dir, prompt_version)
    inner = make_model(settings)
    identity = model_identity(settings, inner)
    model = GuardedCachedModel(
        inner,
        {"prompt": prompt.version, "prompt_sha256": prompt.sha256, **identity},
        CACHE,
        max_calls,
        max_tokens,
    )
    backend, embedder = AzureSearchBackend(settings), OpenAIEmbedder(settings)
    from app.policy_rag.chunking import chunk_corpus

    chunk_text = {c.chunk_id: c.text for c in chunk_corpus()}
    per_doc: dict[str, Any] = {}
    cost = 0.0
    cache_hits = 0
    for doc_id in dev:
        doc = manifest[doc_id]
        payer = CMS if doc["source"] == "cms" else doc["payer"]
        model.replies = []
        result = extract_criteria(
            payer,
            doc["scenario"],
            DIAGNOSES[doc["scenario"]],
            date.fromisoformat(doc["effective_date"]),
            model=model,
            backend=backend,
            embedder=embedder,
            settings=settings,
            prompt=prompt,
        )
        cache_hits += sum(hit for _, hit in model.replies)
        if not all(hit for _, hit in model.replies):
            cost += result.run.cost_usd or 0.0
        counts, rows = score(result, labels[doc_id], chunk_text)
        per_doc[doc_id] = {
            "counts": counts,
            "rows": rows,
            "status": result.status,
            "issues": [i.model_dump() for i in result.issues],
            "unmapped": [u.model_dump(mode="json") for u in result.unmapped],
            "criteria": [c.model_dump(mode="json") for c in result.criteria],
            "retrieved": result.retrieved,
        }
    summary = summarize({d: v["counts"] for d, v in per_doc.items()})
    synthetic = {d: v["counts"] for d, v in per_doc.items() if manifest[d]["source"] != "cms"}
    checked = None
    if targets is not None:
        reported = summarize(synthetic)
        checked = {
            "file": targets["file"],
            "sha256": targets["sha256"],
            "applies_to": sorted(synthetic),
            "results": [
                {
                    **t,
                    "value": reported[t["metric"]],
                    "met": reported[t["metric"]] is not None and reported[t["metric"]] >= t["min"],
                }
                for t in targets["targets"]
            ],
        }
    record = {
        "date": date.today().isoformat(),
        "split": split,
        "prompt": {"version": prompt.version, "sha256": prompt.sha256},
        "deployment": inner.deployment,
        "model_identity": identity,
        "git": git_commit(),
        "splits_sha256": hashlib.sha256(SPLITS.read_bytes()).hexdigest(),
        "calls": model.calls,
        "cache_hits": cache_hits,
        "tokens": model.tokens,
        "cost_usd": round(cost, 6),
        "summary": summary,
        "summary_synthetic": summarize(synthetic) if synthetic else None,
        "targets": checked,
        "policies": per_doc,
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{record['date']}_{prompt.version}_{slug(inner.deployment)}_{split}"
    (results_dir / f"{stem}.json").write_text(json.dumps(record, indent=2) + "\n", "utf-8")
    (results_dir / f"{stem}.md").write_text(_markdown(record), "utf-8")
    return record


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Criteria extraction scored against the labels.")
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="extract and score the dev policies (paid model calls)")
    r.add_argument("--prompt", default=CRITERIA_PROMPT_VERSION, help="prompt version")
    r.add_argument("--max-calls", type=int, default=12)
    r.add_argument("--max-tokens", type=int, default=60_000)
    r.add_argument("--split", choices=["dev", "test"], default="dev")
    r.add_argument("--force", action="store_true", help="allow a second test run")
    f = sub.add_parser("freeze", help="record the label hashes of both splits again")
    f.add_argument("--frozen-on", required=True)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        freeze(args.frozen_on)
        return
    record = run(args.max_calls, args.max_tokens, args.prompt, split=args.split, force=args.force)
    print(_markdown(record))


if __name__ == "__main__":
    main()
