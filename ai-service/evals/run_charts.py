"""PDF extraction eval on the synthetic charts (PLAN.md Phase 3 Task 5), vs a pasted-text baseline.

Two systems, both with the default lumbar prompt, PHI redacted before every call:
- `pdf`: each document's PDF is ingested (text layer, else local Tesseract OCR; the deployed path
  uses Document Intelligence), extracted on its own (`app.chart.extract_document`, with OCR quote
  snapping) and the documents are merged (`app.chart.reconcile`);
- `pasted`: the chart's page texts, as generated, pasted into one document and extracted in one
  call, as a user would paste a chart today.
Both are scored on the chart labels: field accuracy (normalized names, as `evals/metrics.py`),
CONFLICT found on the conflict fields, and, for the PDF path, provenance: a correct value's quotes
are on a labelled document and page ("traced"), and come from every labelled document ("all
sources", for values stated in two documents). Charts with a held-out format (test only) are
reported separately.

Model replies are cached in `evals/.cache/llm` and runs are capped (`--max-calls`, `--max-tokens`),
so a repeat run costs nothing. `--estimate` counts calls and tokens without calling the model.
The test split is run once (a second run needs --force), against targets committed first
(`evals/targets.yaml`, milestone `phase3_pdf`).

    uv run python -m evals.run_charts --split dev --estimate
    uv run python -m evals.run_charts --split dev --max-calls 80
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from app.chart import ChartEvidence, extract_document, reconcile
from app.config import Settings, get_settings
from app.extraction.prompts import load_prompt
from app.extraction.service import RETRY_PROMPT_VERSION, extract_evidence
from app.ingest.pdf import IngestedDocument, ingest_pdf_cached
from app.ingest.tesseract import TesseractOcr
from app.llm import ChatModel, make_model
from app.redaction import redact
from app.schemas.evidence import EVIDENCE_FIELDS
from app.schemas.extraction import ExtractResult
from evals.charts import ChartCase
from evals.generators.charts import DATASET, DEFAULT_SEED, generate, render, verify
from evals.metrics import _same
from evals.run_eval import CACHE, TARGETS, GuardedCachedModel, milestone_targets, model_identity

BUILD = DATASET / "build"
RESULTS = Path(__file__).resolve().parent / "results" / "charts"
MILESTONE = "phase3_pdf"
PROMPT_TOKENS_PER_CALL = 2200  # template and schema (owner's estimate); the document is added


def ingest_chart(
    case: ChartCase, settings: Settings, build: Path = BUILD
) -> list[IngestedDocument]:
    folder = build / case.id
    if not all((folder / f"{d.doc_id}.pdf").exists() for d in case.documents):
        render([case], DEFAULT_SEED, build)
    ocr = TesseractOcr(settings)
    return [
        ingest_pdf_cached(
            d.doc_id, d.doc_type, (folder / f"{d.doc_id}.pdf").read_bytes(), settings, ocr
        )
        for d in case.documents
    ]


def pasted_text(case: ChartCase) -> str:
    return "\n\n".join(t for d in case.documents for t in d.page_texts)


def extract_pasted(case: ChartCase, model: ChatModel, settings: Settings) -> ExtractResult:
    redaction = redact(pasted_text(case))
    result = extract_evidence(redaction.text, model, settings)
    return ExtractResult.model_validate_json(redaction.restore_json(result.model_dump_json()))


def _expected_conflicts(case: ChartCase) -> set[str]:
    return {w.field for w in case.expected_warnings if w.code == "CONFLICT" and w.field}


def score_pdf(case: ChartCase, chart: ChartEvidence) -> Counter[str]:
    c: Counter[str] = Counter()
    for name in EVIDENCE_FIELDS:
        gold = case.expected[name]
        got = chart.fields[name]
        c["fields"] += 1
        c["correct"] += _same(got.value, gold.value, True)
        if got.value is not None and gold.quotes and _same(got.value, gold.value, True):
            labelled = {(q.doc_id, q.page) for q in gold.quotes}
            found = {(q.doc_id, q.page) for q in got.quotes}
            c["provenance_fields"] += 1
            c["traced"] += bool(labelled & found)
            if len({q.doc_id for q in gold.quotes}) > 1:
                c["multi_source_fields"] += 1
                c["all_sources"] += {q.doc_id for q in gold.quotes} <= {
                    q.doc_id for q in got.quotes
                }
            c["approximate_quotes"] += sum(q.approximate for q in got.quotes)
    found_conflicts = {w.field for w in chart.warnings if w.code == "CONFLICT"}
    for name in _expected_conflicts(case):
        c["conflicts"] += 1
        c["conflicts_found"] += name in found_conflicts
    c["false_conflicts"] += len(found_conflicts - _expected_conflicts(case))
    c["needs_manual_entry"] += len(chart.needs_manual_entry)
    return c


def score_pasted(case: ChartCase, result: ExtractResult) -> Counter[str]:
    c: Counter[str] = Counter()
    for name in EVIDENCE_FIELDS:
        value = getattr(result.evidence, name).value if result.evidence else None
        c["fields"] += 1
        c["correct"] += _same(value, case.expected[name].value, True)
    found = (
        {w.field for w in result.evidence.warnings if w.code == "CONFLICT"}
        if result.evidence
        else set()
    )
    for name in _expected_conflicts(case):
        c["conflicts"] += 1
        c["conflicts_found"] += name in found
    c["false_conflicts"] += len({f for f in found if f} - _expected_conflicts(case))
    c["needs_manual_entry"] += result.evidence is None
    return c


def _summary(c: Counter[str]) -> dict[str, Any]:
    def rate(num: str, den: str) -> float | None:
        return round(c[num] / c[den], 4) if c[den] else None

    return {
        "accuracy": rate("correct", "fields"),
        "conflict_recall": rate("conflicts_found", "conflicts"),
        "traced": rate("traced", "provenance_fields"),
        "all_sources": rate("all_sources", "multi_source_fields"),
        "counts": dict(sorted(c.items())),
    }


def estimate(cases: Sequence[ChartCase]) -> dict[str, Any]:
    docs = [d for c in cases for d in c.documents]
    chars = sum(len(t) for d in docs for t in d.page_texts)
    calls = len(docs) + len(cases)
    tokens = calls * PROMPT_TOKENS_PER_CALL + 2 * chars // 4  # documents are sent twice
    return {"charts": len(cases), "documents": len(docs), "calls": calls, "prompt_tokens": tokens}


def run(
    split: str, model: ChatModel, settings: Settings, max_calls: int, max_tokens: int
) -> dict[str, Any]:
    verify()
    cases = [c for c in generate(DEFAULT_SEED) if c.split == split]
    prompt = load_prompt(settings.prompts_dir, settings.extract_prompt_version)
    retry = load_prompt(settings.prompts_dir, RETRY_PROMPT_VERSION)
    identity = model_identity(settings, model)
    guarded = GuardedCachedModel(
        model,
        {
            **identity,
            "prompt_version": prompt.version,
            "prompt_sha256": prompt.sha256,
            "retry_sha256": retry.sha256,
        },
        CACHE,
        max_calls,
        max_tokens,
    )
    rows: list[dict[str, Any]] = []
    for case in cases:
        documents = ingest_chart(case, settings)
        per_doc = [extract_document(d, guarded, settings) for d in documents]
        chart = reconcile(per_doc)
        pasted = extract_pasted(case, guarded, settings)
        rows.append(
            {
                "id": case.id,
                "variant": case.variant,
                "held_out": case.held_out_formats,
                "pages": case.pages,
                "ocr_pages": sum(p.method == "ocr" for d in documents for p in d.pages),
                "pdf": {"chart": chart.model_dump(mode="json"), "score": score_pdf(case, chart)},
                "pasted": {
                    "evidence": pasted.evidence.model_dump(mode="json")
                    if pasted.evidence
                    else None,
                    "score": score_pasted(case, pasted),
                },
            }
        )
    groups = {
        "all": rows,
        "seen_formats": [r for r in rows if not r["held_out"]],
        "held_out_formats": [r for r in rows if r["held_out"]],
    }
    summary = {
        name: {
            system: _summary(sum((r[system]["score"] for r in group), Counter()))
            for system in ("pdf", "pasted")
        }
        for name, group in groups.items()
        if group
    }
    cost = sum(
        reply.prompt_tokens * (settings.price_input_per_mtok or 0) / 1e6
        + reply.completion_tokens * (settings.price_output_per_mtok or 0) / 1e6
        for reply, hit in guarded.replies
        if not hit
    )
    result: dict[str, Any] = {
        "run": {
            "date": date.today().isoformat(),
            "split": split,
            "charts": len(cases),
            "prompt_version": prompt.version,
            "model": identity,
            "ocr": TesseractOcr(settings).name,
            "ocr_quote_max_error_rate": settings.ocr_quote_max_error_rate,
            "new_calls": guarded.calls,
            "new_tokens": guarded.tokens,
            "cached_replies": sum(hit for _, hit in guarded.replies),
            "cost_usd_new_calls": round(cost, 4),
        },
        "summary": summary,
        "charts": [
            {
                **r,
                "pdf": {**r["pdf"], "score": dict(r["pdf"]["score"])},
                "pasted": {**r["pasted"], "score": dict(r["pasted"]["score"])},
            }
            for r in rows
        ],
    }
    if split == "test":
        t = milestone_targets(TARGETS, MILESTONE)
        result["targets"] = {
            "file": t["file"],
            "sha256": t["sha256"],
            "results": check_targets(summary, t["targets"]),
        }
    return result


def check_targets(summary: dict[str, Any], targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for t in targets:
        group = summary.get(t.get("group", "all"), {})
        value = group.get(t.get("system", "pdf"), {}).get(t["metric"])
        if "min" in t:
            met = value is not None and value >= t["min"]
        else:  # at most `max_below` under the pasted baseline
            base = group.get("pasted", {}).get(t["metric"])
            met = value is not None and base is not None and value >= base - t["max_below"]
        out.append({**t, "value": value, "met": met})
    return out


def to_markdown(r: dict[str, Any]) -> str:
    run_info = r["run"]
    lines = [
        f"# PDF extraction eval, {run_info['split']} ({run_info['charts']} charts)",
        "",
        f"Prompt `{run_info['prompt_version']}`, model `{run_info['model']['deployment']}`, OCR "
        f"{run_info['ocr']}. New calls {run_info['new_calls']} ({run_info['new_tokens']} tokens, "
        f"${run_info['cost_usd_new_calls']}), cached replies {run_info['cached_replies']}.",
        "",
        "| charts | system | accuracy | conflict recall | traced to page | all sources |",
        "|---|---|---|---|---|---|",
    ]
    for group, systems in r["summary"].items():
        for system, s in systems.items():
            cells = [s["accuracy"], s["conflict_recall"], s["traced"], s["all_sources"]]
            shown = " | ".join("-" if v is None else str(v) for v in cells)
            lines.append(f"| {group} | {system} | {shown} |")
    lines += [
        "",
        "| chart | variant | held out | pdf correct | pasted correct |",
        "|---|---|---|---|---|",
    ]
    for c in r["charts"]:
        p, b = c["pdf"]["score"], c["pasted"]["score"]
        held = ", ".join(c["held_out"]) or "-"
        lines.append(
            f"| {c['id']} | {c['variant']} | {held} | {p['correct']}/{p['fields']} | "
            f"{b['correct']}/{b['fields']} |"
        )
    if "targets" in r:
        lines += ["", "| target | value | met |", "|---|---|---|"]
        for t in r["targets"]["results"]:
            bound = f"≥ {t['min']}" if "min" in t else f"within {t['max_below']} of pasted"
            name = f"{t.get('group', 'all')} {t.get('system', 'pdf')} {t['metric']} {bound}"
            lines.append(f"| {name} | {t['value']} | {'yes' if t['met'] else 'no'} |")
    return "\n".join(lines) + "\n"


def write(result: dict[str, Any]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    run_info = result["run"]
    base = RESULTS / (
        f"{run_info['date']}_{run_info['prompt_version']}_{run_info['model']['deployment']}"
        f"_charts-{run_info['split']}"
    )
    # the model name has dots ("gpt-4.1-mini"), so suffixes are appended, not replaced
    json_path, md_path = Path(f"{base}.json"), Path(f"{base}.md")
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(to_markdown(result), encoding="utf-8")
    return json_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="PDF extraction eval on the synthetic charts.")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--estimate", action="store_true", help="count calls; no model calls")
    parser.add_argument("--max-calls", type=int, default=0)
    parser.add_argument("--max-tokens", type=int, default=400_000)
    parser.add_argument("--force", action="store_true", help="allow a second test run")
    args = parser.parse_args(argv)
    cases = [c for c in generate(DEFAULT_SEED) if c.split == args.split]
    if args.estimate:
        print(json.dumps(estimate(cases), indent=2))
        return
    if args.split == "test" and any(RESULTS.glob("*_charts-test.json")) and not args.force:
        raise SystemExit("the test split has been run already; a second run needs --force")
    settings = get_settings()
    result = run(args.split, make_model(settings), settings, args.max_calls, args.max_tokens)
    print(to_markdown(result))
    print(write(result))


if __name__ == "__main__":
    main()
