"""Choose Tesseract settings on a fixed sample of dev scanned pages (never the test split).

Usage: uv run python -m priorauth_evals.ocr_settings_sweep --pack medicare/dme-mac/cpap/v1.2
Writes evals/results/<pack-slug>/ocr-settings-sweep-dev.json. Selection rule: highest exact
field-quote survival (what extraction and grounding depend on); differences within one percentage
point count as ties, broken by alphanumeric CER.
Raw CER is reported but not used: it penalizes stray punctuation from scan specks more than lines
split into columns, which is the worse failure for extraction. The choice goes in
config/settings.yaml and is documented in the evals notes.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import time

import pypdfium2 as pdfium

from priorauth.config import PROJECT_ROOT, load_settings
from priorauth.ingest.tesseract import TesseractOcr
from priorauth.schemas.answer_key import CaseKey
from priorauth_evals.textmatch import alnum_cer, cer, quote_found

CONFIGS = [(3, 300), (4, 300), (6, 300), (11, 300), (6, 400), (4, 400)]  # (psm, dpi)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--pages", type=int, default=40)
    args = ap.parse_args()
    settings = load_settings()
    data = settings.pack_dir(args.pack) / "dataset"
    split = json.loads((data / "split-v3.json").read_text(encoding="utf-8"))
    pages = []  # (case_id, doc_id, page number, gold text, gold quotes on that page)
    for cid in split["dev"]:
        key = CaseKey.model_validate_json((data / "answer_keys" / f"{cid}.json").read_text("utf-8"))
        for d in key.documents:
            if d.rendering != "scanned":
                continue
            for i, text in enumerate(d.pages, start=1):
                quotes = [
                    loc.quote
                    for m in key.field_mentions
                    if m.doc_id == d.doc_id
                    for loc in m.locations
                    if loc.page == i
                ]
                pages.append((cid, d.doc_id, i, text, quotes))
    sample = random.Random(20261121).sample(pages, min(args.pages, len(pages)))

    results = []
    for psm, dpi in CONFIGS:
        s = settings.ingest.model_copy(update={"tesseract_psm": psm, "ocr_dpi": dpi})
        ocr = TesseractOcr(s)
        cers, alnum, found, fuzzy, n_quotes, secs = [], [], 0, 0, 0, []
        for cid, doc_id, page_no, gold, quotes in sample:
            pdf = pdfium.PdfDocument(str(data / "cases" / cid / f"{doc_id}.pdf"))
            image = pdf[page_no - 1].render(scale=dpi / 72, grayscale=True).to_pil()
            pdf.close()
            t0 = time.perf_counter()
            text = ocr.recognize(image).text
            secs.append(time.perf_counter() - t0)
            cers.append(cer(text, gold))
            alnum.append(alnum_cer(text, gold))
            for q in quotes:
                n_quotes += 1
                found += quote_found(q, text)
                fuzzy += quote_found(q, text, max_error_rate=0.1)
        results.append(
            {
                "psm": psm,
                "dpi": dpi,
                "pages": len(sample),
                "cer_mean": round(statistics.mean(cers), 4),
                "cer_median": round(statistics.median(cers), 4),
                "alnum_cer_mean": round(statistics.mean(alnum), 4),
                "quotes": n_quotes,
                "quote_exact_rate": round(found / n_quotes, 4),
                "quote_within_10pct_rate": round(fuzzy / n_quotes, 4),
                "seconds_per_page": round(statistics.mean(secs), 2),
            }
        )
        print(results[-1])
    out_dir = PROJECT_ROOT / "evals" / "results" / args.pack.replace("/", "-")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "ocr-settings-sweep-dev.json"
    report = {
        "split": "dev",
        "sample_seed": 20261121,
        "engine": TesseractOcr(settings.ingest).name.split(" (")[0],
        "results": results,
    }
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
