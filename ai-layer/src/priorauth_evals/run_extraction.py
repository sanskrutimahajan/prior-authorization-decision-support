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
from pathlib import Path
from typing import Any

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.extraction.extract import ExtractionConfig, extract_case
from priorauth.ingest.tesseract import TesseractOcr
from priorauth.llm.base import LLMError
from priorauth.llm.cache import CachedProvider
from priorauth.llm.factory import make_provider, provider_options
from priorauth.policy.fields import load_fieldset
from priorauth_evals.ingested import ingest_case


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--milestone")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--run-id")
    ap.add_argument(
        "--cases-file",
        type=Path,
        help="JSON file with a `cases` list (dev only), e.g. the tuning subset",
    )
    ap.add_argument(
        "--prompt-version", help="override prompts.extract_version (recorded in run.json)"
    )
    ap.add_argument(
        "--output-schema-version",
        type=int,
        choices=[1, 2],
        help="override extraction.output_schema_version (recorded in run.json)",
    )
    ap.add_argument(
        "--no-cache",
        action="store_true",
        help="call the model for every document; neither read nor write the response cache "
        "(determinism check before a test run, ADR 008 amendment)",
    )
    ap.add_argument(
        "--settings", type=Path, help="alternative settings file (default: config/settings.yaml)"
    )
    args = ap.parse_args()
    if args.split == "test" and not args.milestone:
        raise SystemExit("test split is scored once per milestone: pass --milestone")
    settings = load_settings(args.settings)
    pack_dir = settings.pack_dir(args.pack)
    data = pack_dir / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    case_ids = split[args.split][: args.limit] if args.limit else split[args.split]
    if args.cases_file:
        wanted = json.loads(args.cases_file.read_text(encoding="utf-8"))["cases"]
        if not set(wanted) <= set(split[args.split]):
            raise SystemExit(f"--cases-file lists cases outside the {args.split} split")
        case_ids = [c for c in split[args.split] if c in set(wanted)]
    if args.output_schema_version:
        settings = settings.model_copy(
            update={
                "extraction": settings.extraction.model_copy(
                    update={"output_schema_version": args.output_schema_version}
                )
            }
        )
    version = args.prompt_version or settings.prompts.extract_version
    template = (pack_dir / "prompts" / f"{version}.md").read_text(encoding="utf-8")
    cfg = ExtractionConfig(
        fieldset=load_fieldset(pack_dir / "extraction" / "fields.yaml"),
        prompt_template=template,
        prompt_version=version,
        repair_attempts=settings.llm.repair_attempts,
        year_pivot=settings.extraction.two_digit_year_pivot,
        output_schema_version=settings.extraction.output_schema_version,
        ocr_quote_max_error_rate=settings.extraction.ocr_quote_max_error_rate,
    )
    model = make_provider(settings.llm)
    try:
        # fail before any ingest work if the model server or the model is not available
        digest = model.model_digest()
    except LLMError as e:
        raise SystemExit(f"model server not ready: {e}") from e
    provider = CachedProvider(
        model,
        PROJECT_ROOT / settings.paths.cache_dir,
        version,
        provider_options(model),
        enabled=not args.no_cache,
    )
    ocr = TesseractOcr(settings.ingest)
    run_id = args.run_id or dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir = PROJECT_ROOT / settings.paths.runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    timings: list[float] = []
    failed_docs: list[str] = []
    unreadable_docs: dict[str, str] = {}
    per_doc: list[float] = []
    for cid in case_ids:
        ingested = ingest_case(
            data / "cases" / cid,
            settings.ingest,
            ocr,
            PROJECT_ROOT / settings.paths.ingest_cache_dir,
        )
        docs = ingested.documents
        unreadable_docs |= ingested.unreadable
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
        skipped = f", unreadable {sorted(ingested.unreadable)}" if ingested.unreadable else ""
        print(f"{cid}: {len(docs)} docs, {elapsed:.1f}s, model calls {new_calls}{skipped}")
    meta: dict[str, Any] = {
        "run_id": run_id,
        "date": dt.date.today().isoformat(),
        "pack": args.pack,
        "dataset_version": split["dataset_version"],
        "split": args.split,
        "milestone": args.milestone,
        "cases": case_ids,
        "cases_file": str(args.cases_file) if args.cases_file else None,
        "provider": settings.llm.provider,
        "model": model.model_name,
        "model_digest": digest,
        "options": provider_options(model),
        "prompt_version": version,
        "output_schema_version": settings.extraction.output_schema_version,
        "ocr_quote_max_error_rate": settings.extraction.ocr_quote_max_error_rate,
        "fieldset_version": cfg.fieldset.fieldset_version,
        "ocr_engine": ocr.name,
        "cache": {"enabled": provider.enabled, "hits": provider.hits, "misses": provider.misses},
        "documents_model_call_failed": failed_docs,
        "documents_unreadable": unreadable_docs,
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
