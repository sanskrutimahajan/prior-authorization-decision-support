"""Retrieval eval: 40 labelled questions over the policy index (PLAN.md Phase 2, Task 7).

Each question in `evals/datasets/retrieval/questions.jsonl` names the chunks that answer it and
the filter the criteria extraction would use (scenario, as-of date, and the payer, or the doc id
for the CMS LCD). `search()` from `app/policy_rag/index.py` returns the top 10 chunks; the eval
reports recall@5 (share of a question's relevant chunks in the top 5, averaged) and MRR@10
(1 / rank of the first relevant chunk, 0 if none in the top 10), overall and per category.

The dev/test split is frozen in `splits.json` with a SHA-256 of each split's questions and
labels; a run refuses to start if they changed. Iteration uses dev only; the test split is run
once (a second test run needs --force), against targets committed first in `evals/targets.yaml`
(milestone `phase2_retrieval`); the result records the file's SHA-256 and each target, met or not.

    uv run python -m evals.run_retrieval freeze --frozen-on 2026-12-29
    uv run python -m evals.run_retrieval run --split dev
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from app.config import Settings, get_settings
from app.policy_rag.index import AzureSearchBackend, Embedder, IndexBackend, OpenAIEmbedder, search
from evals.run_eval import TARGETS, milestone_targets

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "datasets" / "retrieval"
QUESTIONS = DATASET / "questions.jsonl"
SPLITS = DATASET / "splits.json"
RESULTS = ROOT / "results" / "retrieval"
K = 5
TOP = 10
MILESTONE = "phase2_retrieval"


def load_questions(path: Path = QUESTIONS) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def labels_sha256(questions: list[dict[str, Any]], ids: list[str]) -> str:
    by_id = {q["id"]: q for q in questions}
    payload = json.dumps([by_id[i] for i in sorted(ids)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def stratified_split(questions: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Alternate dev/test within each category, in id order."""
    seen: dict[str, int] = defaultdict(int)
    out: dict[str, list[str]] = {"dev": [], "test": []}
    for q in sorted(questions, key=lambda q: q["id"]):
        out["dev" if seen[q["category"]] % 2 == 0 else "test"].append(q["id"])
        seen[q["category"]] += 1
    return out


def freeze(frozen_on: str, force: bool = False, splits_path: Path = SPLITS) -> None:
    if splits_path.exists() and not force:
        raise SystemExit(f"{splits_path} exists; re-freezing needs --force")
    questions = load_questions()
    splits = stratified_split(questions)
    manifest = {
        "frozen_on": frozen_on,
        "questions": "evals/datasets/retrieval/questions.jsonl",
        "splits": splits,
        "labels_sha256": {n: labels_sha256(questions, ids) for n, ids in splits.items()},
    }
    splits_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def split_questions(split: str, splits_path: Path = SPLITS) -> list[dict[str, Any]]:
    manifest = json.loads(splits_path.read_text(encoding="utf-8"))
    questions = load_questions()
    ids = manifest["splits"][split]
    if labels_sha256(questions, ids) != manifest["labels_sha256"][split]:
        raise SystemExit(f"the {split} questions or labels changed since the split was frozen")
    by_id = {q["id"]: q for q in questions}
    return [by_id[i] for i in ids]


def recall_at(ranked: Sequence[str], relevant: Sequence[str], k: int = K) -> float:
    return len(set(ranked[:k]) & set(relevant)) / len(relevant)


def reciprocal_rank(ranked: Sequence[str], relevant: Sequence[str], top: int = TOP) -> float:
    for rank, chunk_id in enumerate(ranked[:top], 1):
        if chunk_id in relevant:
            return 1 / rank
    return 0.0


class CountingEmbedder:
    """Counts the embedding tokens `search()` uses, for the cost line."""

    def __init__(self, inner: Embedder) -> None:
        self.inner = inner
        self.tokens = 0
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> tuple[list[list[float]], int]:
        vectors, used = self.inner.embed(texts)
        self.tokens += used
        self.calls += 1
        return vectors, used


def _mean(xs: list[float]) -> float:
    return round(sum(xs) / len(xs), 4) if xs else 0.0


def run(
    split: str,
    backend: IndexBackend,
    embedder: Embedder,
    semantic: bool,
    settings: Settings | None = None,
    targets_file: Path = TARGETS,
) -> dict[str, Any]:
    targets = milestone_targets(targets_file, MILESTONE) if split == "test" else None
    counter = CountingEmbedder(embedder)
    rows: list[dict[str, Any]] = []
    for q in split_questions(split):
        hits = search(
            backend,
            counter,
            q["question"],
            scenario=q["scenario"],
            as_of=date.fromisoformat(q["as_of"]),
            payer=q["payer"],
            doc_id=q["doc_id"],
            top=TOP,
            semantic=semantic,
        )
        ranked = [h.chunk_id for h in hits]
        rows.append(
            {
                "id": q["id"],
                "category": q["category"],
                "recall_at_5": recall_at(ranked, q["relevant"]),
                "reciprocal_rank": reciprocal_rank(ranked, q["relevant"]),
                "relevant": q["relevant"],
                "top": ranked,
            }
        )
    by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_category[r["category"]].append(r)

    def summary(rs: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "questions": len(rs),
            "recall_at_5": _mean([r["recall_at_5"] for r in rs]),
            "mrr_at_10": _mean([r["reciprocal_rank"] for r in rs]),
        }

    price = settings.price_embedding_per_mtok if settings else None
    overall = summary(rows)
    checked = None
    if targets is not None:
        checked = {
            "file": targets["file"],
            "sha256": targets["sha256"],
            "results": [
                {**t, "value": overall[t["metric"]], "met": overall[t["metric"]] >= t["min"]}
                for t in targets["targets"]
            ],
        }
    return {
        "date": date.today().isoformat(),
        "split": split,
        "semantic": semantic,
        "k": K,
        "top": TOP,
        "splits_sha256": hashlib.sha256(SPLITS.read_bytes()).hexdigest(),
        "embedding_calls": counter.calls,
        "embedding_tokens": counter.tokens,
        "cost_usd": round(counter.tokens * price / 1_000_000, 6) if price is not None else None,
        "summary": overall,
        "targets": checked,
        "by_category": {c: summary(rs) for c, rs in sorted(by_category.items())},
        "questions": rows,
    }


def to_markdown(result: dict[str, Any]) -> str:
    s = result["summary"]
    lines = [
        f"# Retrieval eval, {result['split']} split ({result['date']})",
        "",
        f"Hybrid search{' + semantic ranker' if result['semantic'] else ''}, top {result['top']}. "
        f"{s['questions']} questions: **recall@5 {s['recall_at_5']:.3f}**, "
        f"**MRR@10 {s['mrr_at_10']:.3f}**. Embedding tokens {result['embedding_tokens']}, "
        f"cost ${result['cost_usd']}.",
        "",
        *(
            f"Target {t['metric']} >= {t['min']}: {t['value']:.3f}, "
            f"{'met' if t['met'] else 'NOT met'}."
            for t in (result["targets"] or {}).get("results", [])
        ),
        "",
        "| category | questions | recall@5 | MRR@10 |",
        "|---|---|---|---|",
    ]
    for c, v in result["by_category"].items():
        lines.append(f"| {c} | {v['questions']} | {v['recall_at_5']:.3f} | {v['mrr_at_10']:.3f} |")
    misses = [q for q in result["questions"] if q["recall_at_5"] < 1]
    lines += ["", "Questions with a relevant chunk outside the top 5:", ""]
    lines += [
        f"- {q['id']} ({q['category']}): recall@5 {q['recall_at_5']:.2f}, "
        f"RR {q['reciprocal_rank']:.2f}; missing {sorted(set(q['relevant']) - set(q['top'][:5]))}"
        for q in misses
    ] or ["- none"]
    return "\n".join(lines) + "\n"


def write(result: dict[str, Any], force: bool = False, out_dir: Path = RESULTS) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    if result["split"] == "test" and any(out_dir.glob("*_test.json")) and not force:
        raise SystemExit("the test split has been run already; a second run needs --force")
    path = out_dir / f"{result['date']}_{result['split']}.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(to_markdown(result), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--frozen-on", required=True)
    f.add_argument("--force", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--split", choices=["dev", "test"], required=True)
    r.add_argument("--force", action="store_true", help="allow a second test run")
    args = parser.parse_args(argv)
    if args.command == "freeze":
        freeze(args.frozen_on, args.force)
        return
    if args.split == "test" and any(RESULTS.glob("*_test.json")) and not args.force:
        raise SystemExit("the test split has been run already; a second run needs --force")
    settings = get_settings()
    result = run(
        args.split,
        AzureSearchBackend(settings),
        OpenAIEmbedder(settings),
        settings.azure_search_semantic,
        settings,
    )
    print(to_markdown(result))
    print(write(result, args.force))


if __name__ == "__main__":
    main()
