"""Run LLM extraction over cases of a split and save the outputs (gitignored runs/ folder).

Usage:
  uv run python -m priorauth_evals.run_extraction --pack medicare/dme-mac/cpap/v1.2 --split dev \\
      [--limit 5] [--run-id smoke-1]
The test split is refused unless --milestone is given (ADR 008). Outputs:
runs/<run-id>/<case_id>.json (CaseExtraction) and runs/<run-id>/run.json (metadata and timings).
Model responses are cached under .cache/llm, so re-running the same configuration is fast.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import time
from typing import Any

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.extraction.extract import ExtractionConfig, extract_case
from priorauth.ingest.tesseract import TesseractOcr
from priorauth.llm.cache import CachedProvider
from priorauth.llm.ollama import OllamaProvider
from priorauth.policy.fields import load_fieldset
from priorauth_evals.ingested import ingest_case


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--milestone")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--run-id")
    args = ap.parse_args()
    if args.split == "test" and not args.milestone:
        raise SystemExit("test split is scored once per milestone: pass --milestone")
    settings = load_settings()
    pack_dir = settings.pack_dir(args.pack)
    data = pack_dir / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    case_ids = split[args.split][: args.limit] if args.limit else split[args.split]
    version = settings.prompts.extract_version
    template = (pack_dir / "prompts" / f"{version}.md").read_text(encoding="utf-8")
    cfg = ExtractionConfig(
        fieldset=load_fieldset(pack_dir / "extraction" / "fields.yaml"),
        prompt_template=template,
        prompt_version=version,
        repair_attempts=settings.llm.repair_attempts,
        year_pivot=settings.extraction.two_digit_year_pivot,
    )
    ollama = OllamaProvider(settings.llm)
    provider = CachedProvider(
        ollama, PROJECT_ROOT / settings.paths.cache_dir, version, ollama.options()
    )
    ocr = TesseractOcr(settings.ingest)
    run_id = args.run_id or dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir = PROJECT_ROOT / settings.paths.runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    timings: list[float] = []
    failed_docs: list[str] = []
    per_doc: list[float] = []
    for cid in case_ids:
        docs = ingest_case(
            data / "cases" / cid,
            settings.ingest,
            ocr,
            PROJECT_ROOT / settings.paths.ingest_cache_dir,
        )
        t0 = time.perf_counter()
        misses_before = provider.misses
        result = extract_case(cid, list(docs.values()), provider, cfg)
        elapsed = time.perf_counter() - t0
        timings.append(elapsed)
        new_calls = provider.misses - misses_before
        if new_calls:
            per_doc.append(elapsed / new_calls)
        (out_dir / f"{cid}.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
        failed_docs += [
            d.doc_id
            for d in result.documents
            if any("model_call_failed" in v.flags for v in d.values)
        ]
        print(f"{cid}: {len(docs)} docs, {elapsed:.1f}s, model calls {new_calls}")
    meta: dict[str, Any] = {
        "run_id": run_id,
        "date": dt.date.today().isoformat(),
        "pack": args.pack,
        "dataset_version": split["dataset_version"],
        "split": args.split,
        "milestone": args.milestone,
        "cases": case_ids,
        "model": ollama.model_name,
        "model_digest": ollama.model_digest(),
        "options": ollama.options(),
        "prompt_version": version,
        "fieldset_version": cfg.fieldset.fieldset_version,
        "ocr_engine": ocr.name,
        "cache": {"hits": provider.hits, "misses": provider.misses},
        "documents_model_call_failed": failed_docs,
        "seconds_per_case": round(statistics.mean(timings), 1) if timings else None,
        "seconds_per_uncached_model_call": round(statistics.mean(per_doc), 1) if per_doc else None,
    }
    (out_dir / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: meta[k] for k in ("cache", "seconds_per_case", "seconds_per_uncached_model_call")}
        )
    )
    print(f"wrote {out_dir.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
