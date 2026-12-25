"""Measure ingestion quality on a split: text layer vs OCR, character error rate, quote survival.

Usage:
  uv run python -m priorauth_evals.run_ingest_quality --pack medicare/dme-mac/cpap/v1.2 --split dev
The test split is refused unless --milestone is given (ADR 008). Writes
evals/results/<pack-slug>/ingest-quality-<split>-<dataset>.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import time
from collections import defaultdict
from typing import Any

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.ingest.tesseract import TesseractOcr
from priorauth.schemas.answer_key import CaseKey
from priorauth_evals.ingested import ingest_case
from priorauth_evals.textmatch import alnum_cer, cer, normalize, quote_found, wer


def _summary(values: list[float]) -> dict[str, float | int]:
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 4),
        "median": round(statistics.median(values), 4),
        "p90": round(ordered[min(len(ordered) - 1, int(0.9 * len(ordered)))], 4),
        "max": round(ordered[-1], 4),
    }


def _rate(hits: int, n: int) -> dict[str, float | int]:
    return {"n": n, "rate": round(hits / n, 4) if n else 0.0}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--milestone")
    args = ap.parse_args()
    if args.split == "test" and not args.milestone:
        raise SystemExit("test split is scored once per milestone: pass --milestone")
    settings = load_settings()
    data = settings.pack_dir(args.pack) / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    ocr = TesseractOcr(settings.ingest)
    cache = PROJECT_ROOT / settings.paths.ingest_cache_dir

    method_ok, pages_total = 0, 0
    cer_by: dict[str, list[float]] = defaultdict(list)
    wer_ocr: list[float] = []
    alnum_ocr: list[float] = []
    conf_ocr: list[float] = []
    exact_layer = 0
    quotes: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # key -> [n, exact, within 10%]
    unreadable: dict[str, str] = {}
    t0 = time.perf_counter()
    for cid in split[args.split]:
        key = CaseKey.model_validate_json((data / "answer_keys" / f"{cid}.json").read_text("utf-8"))
        ingested = ingest_case(data / "cases" / cid, settings.ingest, ocr, cache)
        docs = ingested.documents
        unreadable |= ingested.unreadable
        gold = {d.doc_id: d for d in key.documents}
        for doc_id, doc in docs.items():
            g = gold[doc_id]
            expected = "ocr" if g.rendering == "scanned" else "text_layer"
            for p in doc.pages:
                pages_total += 1
                method_ok += p.method == expected
                ref = g.pages[p.page - 1]
                cer_by[p.method].append(cer(p.text, ref))
                cer_by[f"{p.method}|{g.doc_type}"].append(cer(p.text, ref))
                if p.method == "ocr":
                    wer_ocr.append(wer(p.text, ref))
                    alnum_ocr.append(alnum_cer(p.text, ref))
                    if p.ocr_confidence is not None:
                        conf_ocr.append(p.ocr_confidence)
                else:
                    exact_layer += normalize(p.text) == normalize(ref)
            for m in key.field_mentions:
                if m.doc_id != doc_id:
                    continue
                method = doc.pages[0].method
                hit = [
                    (
                        quote_found(loc.quote, doc.text_by_page[loc.page]),
                        quote_found(loc.quote, doc.text_by_page[loc.page], max_error_rate=0.1),
                    )
                    for loc in m.locations
                ]
                exact, fuzzy = any(h[0] for h in hit), any(h[1] for h in hit)
                for k in (method, f"{method}|{m.field_id}", f"{method}|{g.doc_type}"):
                    quotes[k][0] += 1
                    quotes[k][1] += exact
                    quotes[k][2] += fuzzy
    elapsed = time.perf_counter() - t0
    n_layer = len(cer_by["text_layer"])
    report: dict[str, Any] = {
        "run": {
            "date": dt.date.today().isoformat(),
            "pack": args.pack,
            "dataset_version": split["dataset_version"],
            "split": args.split,
            "milestone": args.milestone,
            "cases": len(split[args.split]),
            "ocr_engine": ocr.name,
            "ingest_settings": settings.ingest.model_dump(),
            "elapsed_seconds_incl_cache": round(elapsed, 1),
            "documents_unreadable": unreadable,
        },
        "pages": {
            "total": pages_total,
            "text_layer": n_layer,
            "ocr": len(cer_by["ocr"]),
            "method_matches_rendering": _rate(method_ok, pages_total),
        },
        "text_layer": {
            "exact_match_after_whitespace_normalization": _rate(exact_layer, n_layer),
            "cer": _summary(cer_by["text_layer"]),
        },
        "ocr": {
            "cer": _summary(cer_by["ocr"]),
            "alnum_cer": _summary(alnum_ocr),
            "wer": _summary(wer_ocr),
            "mean_word_confidence": _summary(conf_ocr),
            "cer_by_doc_type": {
                k.split("|")[1]: _summary(v)
                for k, v in sorted(cer_by.items())
                if k.startswith("ocr|")
            },
        },
        "field_quote_survival": {
            "definition": "share of gold field mentions with at least one location whose quote is "
            "found in the ingested page text, exactly or within a 10% character error rate "
            "(after whitespace normalization)",
            "by": {
                k: {
                    "n": n,
                    "exact": round(e / n, 4),
                    "within_10pct": round(f / n, 4),
                }
                for k, (n, e, f) in sorted(quotes.items())
            },
        },
    }
    out_dir = PROJECT_ROOT / "evals" / "results" / args.pack.replace("/", "-")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"ingest-quality-{args.split}-{split['dataset_version']}.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("pages", "text_layer")}, indent=1))
    print("ocr cer", report["ocr"]["cer"], "conf", report["ocr"]["mean_word_confidence"])
    for k in ("text_layer", "ocr"):
        print(k, report["field_quote_survival"]["by"].get(k))
    print(f"wrote {out.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
