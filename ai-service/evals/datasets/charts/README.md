# Synthetic multi-page charts (Phase 3)

20 fictional lumbar ESI charts, each 3–8 pages long and split over several PDF documents, for
document ingestion (PLAN.md Phase 3). All data is fictional, including names, dates of birth,
MRNs, member IDs and phone numbers.

Only the generator, its seed, this README and the frozen split manifest (`charts.split.json`) are
committed. The PDFs and labels are rebuilt on demand into a git-ignored folder:

```bash
uv run python -m evals.generators.charts build --out evals/datasets/charts/build
uv run python -m evals.generators.charts verify
```

`build` writes `charts.jsonl` (labels and page texts, in the format defined in `evals/charts.py`)
and one folder per chart with one PDF per document (`--labels-only` skips the PDFs). `verify`
regenerates the charts and compares them with the frozen manifest.

## How it was generated

`evals/generators/charts.py`, seed `11`. Evidence sentences come from the lumbar generator's
banks (`evals/generators/extraction.py`), so labels follow the same rules: negation is false,
absence is unknown, conflicting statements are unknown with a CONFLICT warning. The page layout and
PDF rendering are ported from ai-layer `priorauth_datagen/paged.py` (`evals/generators/paged.py`),
which records where each planted sentence lands. Labels are known by construction and are not
reviewed one by one.

Every expected value carries its quotes as spans: document, page (from 1), and character offsets
into that page's text. Every PHI value is recorded the same way, with its entity type.

## Documents

| type | contents |
|---|---|
| progress_note | history, conflicting statements, earlier-visit blocks, diagnosis and request |
| pt_note | physical therapy discharge summary (narrative) |
| pt_log | PT visit table with a total row (**held out**: test only) |
| imaging_report | lumbar MRI report (imaging available) |
| referral | referral letter (specialist evaluation; sometimes a shoulder PT distractor) |
| fax_cover | fax cover sheet, sent with a scanned referral carrying a fax line (**held out**: test only) |

Scanned documents are rendered to images with slight rotation and noise and saved with no text
layer. Text documents have a text layer with the same words as the page text.

## Charts

Dev (12 charts, 45 pages, no held-out format): complete ×3, negated ×3, absent (no referral),
conflict on physical therapy weeks, agreement ×2 (the same therapy duration stated in two
documents, both quotes kept), conflict on symptom duration, out of scope (lumbar facet joint
injection). Scanned documents: one imaging report, one PT note, one progress note, one referral.

Test (8 charts, 32 pages): complete with a PT log, complete with a fax referral, negated, PT
conflict with a PT log, agreement with a fax referral, absent, out of scope, complete with a
scanned progress note.

The split is designed in `CHARTS`, not drawn at random, so the held-out formats (P-E1) appear only
in test. It was frozen on 2026-12-30, before any model run.

## PHI

Patient name, date of birth and MRN are in every document header; member ID and phone number
are in referrals and fax covers. Evidence quotes never contain PHI. No other names or dates appear
in the text, so anything else a redactor removes is a false positive.

## Checks

`tests/test_charts.py`: the generator matches the frozen manifest; every quote and PHI span equals
its page text; every label passes the validators unchanged; quotes never overlap PHI; every chart
is 3–8 pages; held-out formats are only in test; conflicts are null with CONFLICT and agreements
keep quotes from two documents; a rendered chart's scanned PDFs have no text layer and its text
PDFs carry the page text.
