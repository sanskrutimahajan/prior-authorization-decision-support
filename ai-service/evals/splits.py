"""Frozen dev/test split for an extraction dataset, and the gate in front of every test-split run.

`freeze` writes a manifest next to the dataset: the date, the generator command and seed (no seed
for a hand-written set), the
dataset's SHA-256, and for each split its case ids, a SHA-256 of its labels (expected values,
quotes, warnings and injected values) and a SHA-256 of its note texts. An existing manifest is
never overwritten unless `--force` and `--reason` are given, so a split cannot be changed by
accident; every freeze is appended to the manifest's `history` with its date, reason and the
hashes it replaced. Once a model result file exists for the dataset (a result in `evals/results`
naming it, from a run with a model call), the error lists those files.

`verify` recomputes the hashes and fails on any difference: a regenerated dataset, a moved case or
an edited label all stop the run. A contract test runs it on the committed files.

`open_test_run` is the gate: a run on the test split needs a `--milestone` name, the manifest must
verify, and each milestone may use the test split once (recorded in a ledger next to the
manifest). Dev runs only need the manifest to verify. Prompt iteration uses dev only; reported
results use test only.

    uv run python -m evals.splits freeze --data evals/datasets/extraction/generated.jsonl \
        --seed 42 --frozen-on 2026-12-25
    uv run python -m evals.splits freeze \
        --data evals/datasets/extraction/handwritten/handwritten.jsonl --frozen-on 2026-12-25 \
        --generator "hand-written: drafted by Claude from scenario cards, reviewed by the owner"
    uv run python -m evals.splits verify --data evals/datasets/extraction/generated.jsonl
    uv run python -m evals.splits gate --data evals/datasets/extraction/generated.jsonl \
        --split test --milestone phase1-v2-gpt
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal

from evals.dataset import ExtractionCase, load_cases

SPLITS = ("dev", "test")
Split = Literal["dev", "test"]
MANIFEST_VERSION = 1


class SplitError(RuntimeError):
    """The split cannot be used as it is (missing, changed, or a gate rule is broken)."""


def manifest_path(data: Path) -> Path:
    return data.with_name(f"{data.stem}.split.json")


def ledger_path(data: Path) -> Path:
    return data.with_name(f"{data.stem}.test-runs.jsonl")


def _sha256(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _label(case: ExtractionCase) -> dict[str, Any]:
    return {
        "id": case.id,
        "expected": case.expected.model_dump(mode="json"),
        "expected_warnings": [w.model_dump(mode="json") for w in case.expected_warnings],
        "injected_values": case.injected_values,
    }


def build_manifest(
    cases: list[ExtractionCase], data: Path, seed: int | None, frozen_on: date, generator: str
) -> dict[str, Any]:
    unsplit = [c.id for c in cases if c.split is None]
    if unsplit:
        raise SplitError(f"cases without a split: {', '.join(unsplit[:5])}")
    splits: dict[str, Any] = {}
    for name in SPLITS:
        group = sorted((c for c in cases if c.split == name), key=lambda c: c.id)
        splits[name] = {
            "count": len(group),
            "ids": [c.id for c in group],
            "labels_sha256": _sha256([_label(c) for c in group]),
            "documents_sha256": _sha256([[c.id, c.document_text] for c in group]),
        }
    return {
        "manifest_version": MANIFEST_VERSION,
        "dataset": data.name,
        "dataset_sha256": hashlib.sha256(data.read_bytes()).hexdigest(),
        "frozen_on": frozen_on.isoformat(),
        "generator": generator,
        "seed": seed,
        "splits": splits,
    }


def results_dir(data: Path) -> Path:
    """`evals/results` for a dataset anywhere under `evals/datasets/`."""
    for parent in data.resolve().parents:
        if parent.name == "datasets":
            return parent.parent / "results"
    return data.parent.parent.parent / "results"


def model_results(data: Path, results: Path | None = None) -> list[Path]:
    """Result files of model runs (not baselines) scored on this dataset."""
    found = []
    for path in sorted((results or results_dir(data)).glob("*.json")):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        dataset = report.get("dataset") if isinstance(report, dict) else None
        if isinstance(dataset, dict) and dataset.get("file") == data.name and report.get("run"):
            found.append(path)
    return found


def _hashes(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "dataset_sha256": manifest["dataset_sha256"],
        "splits": {
            s: {k: manifest["splits"][s][k] for k in ("labels_sha256", "documents_sha256")}
            for s in SPLITS
        },
    }


def freeze(
    data: Path,
    seed: int | None,
    frozen_on: date,
    generator: str,
    force: bool = False,
    reason: str | None = None,
    results: Path | None = None,
) -> dict[str, Any]:
    """Freeze the split, or re-freeze it with --force and a reason recorded in `history`.

    Once any model result exists for this dataset, a re-freeze would change what those results were
    scored against; the error says so and names the files, and only --force with --reason goes on.
    """
    out = manifest_path(data)
    previous: dict[str, Any] | None = None
    history: list[dict[str, Any]] = []
    scored: list[Path] = []
    if out.exists():
        previous = json.loads(out.read_text(encoding="utf-8"))
        history = list(previous.get("history", []))
        scored = model_results(data, results)
        if scored and not (force and reason):
            names = ", ".join(p.name for p in scored)
            raise SplitError(
                f"model results exist for {data.name} ({names}); re-freezing needs --force and "
                "--reason"
            )
        if not force:
            raise SplitError(f"{out.name} exists; the split is frozen (use --force to replace it)")
        if not reason:
            raise SplitError("a re-freeze needs --reason (it is recorded in the manifest history)")
    manifest = build_manifest(load_cases(data), data, seed, frozen_on, generator)
    entry: dict[str, Any] = {
        "frozen_on": frozen_on.isoformat(),
        "reason": reason or "initial freeze",
        "previous": _hashes(previous) if previous else None,
    }
    if scored:
        entry["model_results_existed"] = [p.name for p in scored]
    manifest["history"] = [*history, entry]
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify(data: Path) -> dict[str, Any]:
    """Return the manifest if the dataset still matches it; raise SplitError otherwise."""
    path = manifest_path(data)
    if not path.exists():
        raise SplitError(f"no frozen split for {data.name} (run `evals.splits freeze`)")
    frozen: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    current = build_manifest(
        load_cases(data),
        data,
        frozen["seed"],
        date.fromisoformat(frozen["frozen_on"]),
        frozen["generator"],
    )
    problems = [
        f"{name}: {key} changed"
        for name in SPLITS
        for key in ("ids", "labels_sha256", "documents_sha256")
        if current["splits"][name][key] != frozen["splits"][name][key]
    ]
    if current["dataset_sha256"] != frozen["dataset_sha256"]:
        problems.append("dataset file changed")
    if problems:
        raise SplitError(f"{data.name} no longer matches its frozen split: {'; '.join(problems)}")
    return frozen


def _ledger(data: Path) -> list[dict[str, Any]]:
    path = ledger_path(data)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def open_test_run(
    data: Path, split: Split, milestone: str | None, now: datetime | None = None
) -> None:
    """Allow a run on `split`, or raise SplitError. Test runs are recorded once per milestone."""
    verify(data)
    if split == "dev":
        return
    if not milestone:
        raise SplitError("a test-split run needs --milestone (prompt iteration uses dev only)")
    if any(entry["milestone"] == milestone for entry in _ledger(data)):
        raise SplitError(f"milestone {milestone!r} has already used the test split")
    stamp = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    with ledger_path(data).open("a", encoding="utf-8") as f:
        f.write(json.dumps({"milestone": milestone, "opened_at": stamp}) + "\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Freeze, verify and gate the dev/test split.")
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("freeze", help="write the split manifest")
    f.add_argument("--data", type=Path, required=True)
    f.add_argument("--seed", type=int, help="the generator seed (omit for a hand-written set)")
    f.add_argument("--frozen-on", type=date.fromisoformat, required=True)
    f.add_argument("--generator", default="evals/generators/extraction.py")
    f.add_argument("--force", action="store_true", help="replace an existing manifest")
    f.add_argument("--reason", help="why the split is re-frozen (required to re-freeze)")
    v = sub.add_parser("verify", help="check the dataset against its manifest")
    v.add_argument("--data", type=Path, required=True)
    g = sub.add_parser("gate", help="check that a run on a split is allowed")
    g.add_argument("--data", type=Path, required=True)
    g.add_argument("--split", choices=SPLITS, required=True)
    g.add_argument("--milestone")
    args = parser.parse_args(argv)
    try:
        if args.command == "freeze":
            m = freeze(
                args.data, args.seed, args.frozen_on, args.generator, args.force, args.reason
            )
            print(
                f"froze {m['dataset']}: "
                + ", ".join(f"{s} {m['splits'][s]['count']}" for s in SPLITS)
            )
        elif args.command == "verify":
            verify(args.data)
            print(f"{args.data.name} matches its frozen split")
        else:
            open_test_run(args.data, args.split, args.milestone)
            print(f"run on {args.split} allowed")
    except SplitError as e:
        raise SystemExit(f"error: {e}") from e


if __name__ == "__main__":
    main()
