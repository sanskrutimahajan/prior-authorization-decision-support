# Phase 3: LLM extraction and validation, dev smoke run (2026-11-22)

A five-case sanity check, **not a scored evaluation** (Phase 4 does that). Summary file:
[`extraction-smoke-dev-5cases.json`](../../results/medicare-dme-mac-cpap-v1.2/extraction-smoke-dev-5cases.json).
Cases: the first five dev cases (cpap_001, cpap_002, cpap_006, cpap_012, cpap_013), 24 documents.
Model qwen2.5:7b-instruct (Q4_K_M, digest 845dbda0ea48), temperature 0, seed 42, 8192-token context,
prompt `extract-v1`, fields `cpap-fields-v1`.

## How extraction works

1. For each document, only the fields whose `doc_types` include that document type are requested.
   The JSON schema (category values and finding items as enums) and the field instructions are built
   from `extraction/fields.yaml`; the prompt template is `prompts/extract-v1.md` in the pack.
2. Ollama returns JSON constrained to that schema; Pydantic validates it. On failure the model gets
   one repair attempt with the validation error; after that every field is "not found"
   (`invalid_model_output`).
3. Every value must pass, in order: a quote that is found on a page of the ingested text (wrong page
   numbers are corrected and flagged), a value that parses for its type (dates to ISO, numbers to the
   canonical unit, names without titles), a plausible range, and a quote that actually states the
   value (numbers on token boundaries; finding items must be named in their quote). A failure makes
   the value "not found" with a flag; nothing is guessed.
4. Values are merged per field across documents: one value is `found`, different values are
   `conflicting` (all kept with their evidence), none is `not_found`. Pack-declared date-order checks
   run on the merged values (`pass`, `fail`, `not_evaluable`).

## Smoke result

| Outcome per requested (document, field) | All | Text layer | Scanned |
|---|---|---|---|
| Correct value | 97 | 56 | 41 |
| Correct "not found" | 33 | 19 | 14 |
| Miss (value in document, none extracted) | 18 | 11 | 7 |
| Wrong value | 1 | 0 | 1 |
| Total | 149 | 86 | 63 |

- The one wrong value is OCR-caused: the scan read "Type III" as "Type LI" and the model chose
  `hst_type_ii`. Grounding cannot catch this, because the quote matches the OCR text.
- Misses are mostly from the sleep report: channel count (4), event count (3), sleep test date (2),
  hypopnea rule values (3), plus the "absent" diagnosis (2) and index type (2). Six answers said
  "found" with an empty value or quote and were rejected. Recall is the main target for Phase 4.
- Speed: 28.3 seconds per uncached model call on this laptop (M2, 24 GB). A full split (96 cases,
  about 4.5 documents each) is roughly 3.5 hours; responses are cached, so re-scoring is fast.

## Validation-layer fixes made after the first smoke run (all on dev)

- **One bad finding item discarded the whole document.** The model padded `comorbid_conditions`
  with three items that had empty quotes, and strict item validation rejected the document's entire
  answer, including correct dates and symptoms. Item fields are now lenient at parse time; such
  items are rejected one by one (`no_quote`).
- **A finding item could be grounded in a quote that does not name it** ("hypertension, family"
  quoted as "Family history: noncontributory,"). Items now need their canonical name or a listed
  synonym in the quote (`item_not_in_quote`). The synonym lists in `fields.yaml` were extended with
  general clinical wording for this check (2026-11-22), so dev results for findings fields may be
  slightly optimistic; the test split is the check on that.
- **A number could be read out of a non-number** (channels value ": airflow/eflor/HR/SpO?2" parsed
  as 2). Numeric values must now start with their number; leading brackets, colons and comparison
  signs are allowed ("{7}", ": 119", ">=30%"). A unit after a hyphen is recognised ("1.3-h").
- **A test found a real bug**: "3.4" matched inside "23.4" when checking that the quote states the
  value. Numbers are now matched on token boundaries.

## Open for Phase 4

- Improve recall without raising wrong values: prompt `extract-v2` on dev (for example: report every
  field the document states even in narrative; values often sit on the next line).
- Revisit Tesseract mode 6 if split lines show up in errors (Phase 2 note).
- Field-level metrics with bootstrap CIs, evidence-quote correctness, correct "not found" rate,
  breakdowns by field, document type and rendering, and the regex baseline on the same ingested text.
