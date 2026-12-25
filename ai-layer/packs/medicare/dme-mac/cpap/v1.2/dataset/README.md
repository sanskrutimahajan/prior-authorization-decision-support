# Data (`cpap-ds-v3.1`)

All data is synthetic, but it is still handled as PHI (ADR 003). This is the dataset for the clinical
document extraction stage: the same 192 cases as `cpap-ds-v2` (pack v1.1), rendered as PDFs, with a
field-level answer key.

| Path | Contents | Committed |
|---|---|---|
| `roster-v1.json` | Same roster as v2 (byte-identical copy) | yes |
| `cases/<case_id>/` | 4-5 PDFs + `case.json` (document IDs, files and document types only) | yes |
| `answer_keys/<case_id>.json` | Criterion labels, page text of every document, rendering, field mentions (value, page, offsets, quote) and case-level field answers | yes, **evaluator-only** |
| `split-v3.json` | Same dev/test membership as `split-v2.json`, answer-key hashes (file name kept from v3; `dataset_version` inside says v3.1) | yes |
| `spotcheck-v3.md` | Hand-review sheet (one dev case per profile) | yes |
| `dataset-manifest.json` | Versions, seed, document counts, roster, PDF and answer-key hashes, library versions | yes |

Fields are defined in [`../extraction/fields.yaml`](../extraction/fields.yaml); each checklist criterion
lists the fields it reads ([`../checklist.json`](../checklist.json), `cpap-v1.2`).

## What changed from v2

- **Same cases.** gen-2.0 reuses gen-1.1's case plan, designs, per-case seeds and drawn facts (dates,
  AHI, hours, physicians), so every case keeps its profile, criterion labels and expected result. The
  generator refuses to write a case whose labels differ from v2, and a contract test checks it again.
- **Same split.** Case membership is copied from `split-v2.json`; the test split is still unscored.
- **New documents.** Each document type has three layouts (form, table, narrative) and varied headings,
  date formats (ISO, US, long, day-month-year, short), unit spellings (hours or minutes; events/hour,
  /h, per hour), values inside sentences, and distractor numbers (oxygen desaturation index, central
  apnea index, supine and non-supine AHI, SpO2 nadir, order and addendum dates). 98 of 875 documents run
  to two pages; in 25 documents some values appear only on page 2.
- **Results follow-up note** in 113 cases: a post-test visit or phone call that restates the test date,
  the index and the diagnosis consistently with the sleep report.
- **Rendering.** 30% of documents of each type in each split (264 of 875) are scanned-style: the page is
  rasterized at 200 dpi with skew, specks and blur, made bilevel like a fax, and saved with no text layer.
  The other 611 are PDFs with a text layer that matches the page text exactly.

## Field labelling decisions

- **"Suspected OSA" is not a diagnosis.** `osa_diagnosis` is `present` only where a document states the
  diagnosis (impression, problem list, assessment), `absent` where it states the patient does not have
  it, and not found otherwise. This matches v2's CPAP-00 labels.
- **Referring physician is not the ordering physician.** `test_ordering_physician` comes from the order
  only. In profile `p02_absent` (no order on file) the office note says "Sleep study recommended; order
  to follow." so no document implies an order exists.
- **Only a pre-test evaluation visit counts.** `evaluation_visit_date` is the office visit's date when the
  visit evaluated suspected sleep apnea, including when it is dated after the test (`p01_after_test`; the
  date-order check then fails the criterion). A visit for another problem (`p01_absent`) and the results
  follow-up are not found; an undated visit (`p01_undated`) is an unusable mention (below).
- **Study index only.** `respiratory_event_index` is the study's overall AHI or RDI. Positional (supine)
  values and the oxygen desaturation index are distractors, not mentions.
- **Conflicts are kept, not resolved.** In `p04_conflicting_ahi` the office-note addendum gives a second
  index value; the case-level answer is `conflicting` with both values.
- **Findings carry an assertion.** Symptoms are `present` or `negated` ("denies ..."); conditions are
  `present` or `family` (a relative's condition). A negation sentence that names all four symptoms is one
  location for four negated items.
- **Birth date is in every header**, so it is a mention in every document and on every page.
- **Unusable mentions (v3.1, ADR 027).** Where a document refers to a field but gives no usable value,
  the answer key records a mention of kind `unusable` (quote, no value), and the case-level answer is
  `unusable` when no document gives a value. Five profiles, one per kind (6 cases each, 3 dev / 3 test):
  - `p01_undated`: the office visit's date line with no date -> `evaluation_visit_date`;
  - `p02_ambiguous`: the order's "ordered by" line with no signature -> `test_ordering_physician`;
  - `p06_ambiguous`: recording time "see technician log" -> `recording_hours`;
  - `p07_vague`: a scoring-rule sentence with no values -> the three hypopnea fields;
  - `p00_no_dx`: the impression "Results forwarded to the ordering physician for interpretation." and,
    where a follow-up note exists, "sleep study reviewed; formal interpretation pending." ->
    `osa_diagnosis`.
  Profiles with the evidence simply absent (`p01_absent`, `p02_absent`, `p07_absent`) stay not found.

## Not included

- **Adherence notes.** This pack covers initial coverage. NCD 240.4 B.1 limits initial coverage to a
  12-week period and continues coverage only for beneficiaries who benefit from CPAP during it, but the
  NCD does not say how that benefit is documented. Until that text is traced from its source, no
  adherence fields or criteria are defined (owner decision A, 2026-11-21).
- **Cross-document ambiguity beyond the v2 profiles.** Each case still changes one criterion, so every
  error maps to one cause.

## Reproduce

```bash
uv run python -m priorauth_datagen.generate_docs --pack medicare/dme-mac/cpap/v1.2 \
    --split-from medicare/dme-mac/cpap/v1.1      # refuses to overwrite split-v3.json without --force
uv run python -m priorauth_datagen.spotcheck_docs --pack medicare/dme-mac/cpap/v1.2
```

Output is byte-identical across runs with the library versions recorded in the manifest (reportlab,
pypdfium2, Pillow): PDFs carry no wall-clock dates and all random choices are seeded.

## Versions

- `cpap-ds-v3` (gen-2.0, 2026-11-21): paged PDFs (text layer and scanned) and field-level answer key;
  same cases, labels and split as `cpap-ds-v2`.
- `cpap-ds-v3.1` (gen-2.1, 2026-12-20): answer keys gain unusable mentions and the `unusable` field
  answer for the five profiles above (ADR 027): 46 mentions, 42 case-level answers (6 for each of 7
  fields). PDFs byte-identical to v3 (`pdf_sha256` unchanged), split membership unchanged, criterion
  labels unchanged; `answer_keys_sha256` and the split's hashes change. v3 results files are kept;
  v3.1 results are written beside them.
