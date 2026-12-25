# Phase 4, step 2: LLM extraction (prompt v1) on dev, against the regex baseline (2026-12-20)

Dev split only (96 cases, 433 documents); the test split was not run. Results files:
[`field-eval-dev-llm-extract-v1-cpap-ds-v3.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-llm-extract-v1-cpap-ds-v3.json)
and
[`field-eval-dev-regex-fields-v1-cpap-ds-v3.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-regex-fields-v1-cpap-ds-v3.json).
Definitions are in the evaluator and copied into each file. Run `dev-extract-v1`: qwen2.5:7b-instruct
(Q4_K_M, digest 845dbda0ea48), temperature 0, seed 42, prompt `extract-v1`, fields `cpap-fields-v1`; no
failed model calls; 25.0 seconds per uncached model call on AC power. Deterministic decoding, one run.

## Headline (field level, micro-averaged, bootstrap 95% intervals over cases)

| Measure | LLM (prompt v1) | Regex baseline |
|---|---|---|
| Precision | 0.972 (0.965–0.979) | 0.998 (0.995–1.000) |
| Recall | 0.795 (0.775–0.812) | 0.958 (0.946–0.969) |
| F1 | 0.874 (0.860–0.886) | 0.977 (0.971–0.983) |
| Exact-match F1 (dates, numbers, names) | 0.728 | 0.975 |
| Evidence quote correct (of normalized matches) | 0.997 | 0.977 |
| Case-level field correct | 0.798 (n=1632) | 0.963 |
| Correct "not found" (case-level) | 0.996 (n=226) | 0.987 |
| Correct "not found" where the case's evidence is missing | 0.987 (n=74) | 0.960 |
| Conflicts detected | 4 of 5 | 5 of 5 |

F1 by rendering: text layer 0.893 (regex 0.995); scanned 0.831 (regex 0.934).

**Reading it.** The regex baseline was written by the author of the document templates, so it nearly
saturates this synthetic data (stated in every report). The LLM is better at the two safety-relevant
abstention measures (reporting "not found" when evidence is absent, and not taking a visit for another
problem as the evaluation visit) and at quoting evidence, but misses many values (recall 0.795). Its
precision is high because every value must pass grounding and the value-in-quote check.

## Where the LLM misses (recall by field, lowest first)

| Field | LLM recall | Regex recall | Main cause (from the error categories) |
|---|---|---|---|
| sleep_test_channels | 0.044 | 0.985 | Model answers "found" with an empty value; or copies the device phrase instead of the number |
| respiratory_event_count | 0.302 | 0.927 | Mostly "found" with an empty value |
| comorbid_conditions | 0.450 | 1.000 | Items not reported |
| hypopnea_desaturation_pct | 0.633 | 0.767 | Not reported (the value sits at the end of a long rule, often on the next line) |
| sleep_test_type | 0.698 | 0.906 | Wrong category: Type IV devices called "unspecified"; an OCR misread ("Type LI") read as Type II |
| sleep_test_date | 0.737 | 0.966 | Not reported in some layouts |
| recording_hours | 0.742 | 0.914 | Model converts minutes to hours itself ("372 min" reported as "6.2 hours"), which the value-in-quote rule rejects |
| birth_date | 0.887 | 0.968 | Not reported in some headers; OCR noise in the date |

Fields at or above 0.9: ordering and supervising physician, OSA diagnosis, respiratory event index. By
document type, the sleep report holds most misses (recall 0.731, 322 missed values).

## Error categories (counts of document-field pairs)

| Category | Count | What it means | Example (dev) |
|---|---|---|---|
| Not reported | 198 | The model said not found although the document states it | Channel count "(4 channels: …)" not reported |
| Rejected: found but empty value or quote | 121 | The model answered found=true but left value or quote empty | Event counts and channels in text-layer reports |
| Wrong value | 32 | A grounded value that does not match the answer key | "Type IV device" reported as `home_test_unspecified_type` |
| Rejected: quote not on the page | 30 | The quote does not match the page text; 26 of 30 on scanned pages, where the model "corrected" OCR noise | Quote "'Date of service: May 28, 2026" with a different leading character than the OCR text |
| Rejected: value not in quote | 25 | The value and the quote disagree | "6.2 hours" with the quote "Total recording time: 372 min"; a visit date with the quote "Patient seen in person today…" |
| Spurious value | 15 | A value where the document states none | "Suspected obstructive sleep apnea" reported as a present diagnosis |
| Rejected: unparseable | 13 | The value cannot be parsed for its type | Channel value ": airflow/eflor/HR/SpO?2" |
| Rejected: item not in quote / out of range | 4 | Finding not named in its quote; implausible number | — |

**Checked:** the rejections were inspected against the model's raw answers in the response cache; they are
genuine violations of the prompt's rules (computed values, wrong quotes, quotes "corrected" away from
the OCR text), not validator bugs.

## What this means for the next steps

- **Step 3 (unusable-mention status, ADR 027)** is unchanged.
- **Prompt v2 (step 4)** should target, in order of missed values: the "found but empty" pattern (121);
  values not reported in the sleep report (channels, event count, desaturation, test date); copying values
  as written instead of converting (minutes); quoting the line that contains the value; category choice
  for test types; "suspected" is not a diagnosis.
- **Field instructions show only canonical category names today**, not the synonyms or meaning of each
  category; showing them is a likely fix for the test-type errors (engine change to the generated
  instructions, generic across packs).
- **Quotes on OCR pages:** 26 of 30 grounding rejections are on scanned pages. Whether to accept a quote
  that matches the OCR text approximately (with the exact location recorded and a flag) is a design
  decision to take before step 4; it trades strict exact-match grounding for recall on faxes.
- **Unseen formats (agreed rule):** on v1, the regex baseline's F1 is above the LLM's interval. The rule
  is applied to the final dev results after prompt v2.

## Limits

Synthetic data; dev only; templates shared with the regex baseline's author and with the test split; one
deterministic run; three test cases viewed in Phase 1 (nothing tuned on them).
