# Plan step 3: "mentioned without a usable value" status, re-scoring v1 and regex on cpap-ds-v3.1 (2026-12-20)

Dev split only (96 cases); the test split was not run. ADR 027. Results files (written beside the v3
files, which are kept):
[`field-eval-dev-llm-extract-v1-cpap-ds-v3.1.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-llm-extract-v1-cpap-ds-v3.1.json)
and
[`field-eval-dev-regex-fields-v1-cpap-ds-v3.1.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-regex-fields-v1-cpap-ds-v3.1.json).
No model was run: the existing runs `dev-extract-v1` and `dev-regex-fields-v1` were re-scored against
the new answer keys. Their documents are byte-identical between v3 and v3.1 (`pdf_sha256` unchanged).

## What changed

- **Answer keys `cpap-ds-v3.1` (gen-2.1).** 46 unusable mentions and 42 case-level `unusable` answers
  (6 for each of 7 fields) in five profiles; see the dataset README. Criterion labels, split and PDFs
  unchanged.
- **Engine.** Output schema version 2 (`extraction.output_schema_version: 2`) asks for
  `status: found | mentioned_without_value | not_found` per scalar field. An unusable answer must have
  an empty value and a quote grounded on the document like any evidence; otherwise it is rejected with
  a flag (`unusable_with_value`, `unusable_without_quote`, `unusable_ungrounded`). In the cross-document
  merge a value in any document wins over an unusable mention in another. Version 1 stays the default,
  so `extract-v1` runs replay from the cache unchanged.
- **Evaluator.** Unusable mentions are left out of value P/R/F1 and scored on their own: detection
  precision/recall/F1 over (document, field) pairs, quote correctness of detections, and a case-level
  "unusable detected" rate. Correct "not found" and missing evidence count only fields the answer key
  marks not_found, so their denominators shrink (226 -> 205 and 74 -> 53 on dev).

## Re-scored dev results

| Measure | LLM v1 on v3 | LLM v1 on v3.1 | Regex on v3 | Regex on v3.1 |
|---|---|---|---|---|
| Value P / R / F1 | 0.972 / 0.795 / 0.874 | same | 0.998 / 0.958 / 0.977 | same |
| Case-level field correct (n=1632) | 0.798 | 0.786 | 0.963 | 0.950 |
| Correct "not found" | 0.996 (n=226) | 1.000 (n=205) | 0.987 (n=226) | 0.985 (n=205) |
| Missing evidence "not found" | 0.987 (n=74) | 1.000 (n=53) | 0.960 (n=74) | 0.943 (n=53; CI 0.872–1.000) |
| Unusable detected (case level) | n/a | 0 of 21 | n/a | 0 of 21 |
| Unusable detection, pairs (TP/FP/FN) | n/a | 0 / 0 / 23 | n/a | 0 / 0 / 23 |

**Reading it.**
- Value scores are identical, as they should be: an unusable mention adds no value gold.
- Neither system detects the new status, because neither can express it (v1 schema, regex patterns).
  On these 21 dev fields both report not found, except one LLM answer (below). That is the gap step 4
  (prompt `extract-v2` with output schema version 2) is meant to close; it is scored with these
  definitions.
- Case-level field correct drops by 0.012 (LLM) and 0.013 (regex): the fields that used to be
  correct as not found (20 for the LLM, 21 for regex) are now wrong until a system reports
  `unusable`.
- The LLM's only miss on correct "not found" in v3 was an unusable field in v3.1: in `cpap_159`
  (`p00_no_dx`) it reported `osa_diagnosis: present` quoting "Impression: Results forwarded to the
  ordering physician for interpretation." The quote states no diagnosis, so this is a model error
  (counted as a spurious value), and it also shows that the value-in-quote check does not catch a
  category value whose quote does not state it. To look at in step 4 (validator rule for category
  fields, if it can be made general).

## Limits

- Same as every report: the template author wrote the regex baseline and the prompts; dev and test
  share templates, so test measures new cases, not new formats.
- 21 case-level unusable fields on dev (3 cases per profile kind, 7 fields): intervals are wide; report
  counts, not just rates.
