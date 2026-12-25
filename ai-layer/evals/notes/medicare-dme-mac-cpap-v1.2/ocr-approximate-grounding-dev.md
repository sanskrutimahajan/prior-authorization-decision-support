# Approximate quote grounding on OCR pages (ADR 036): effect on the v1 dev run (2026-12-20)

Dev split only (96 cases); the test split was not run. No new model calls: run
`dev-extract-v1-ocr-approx` replays `dev-extract-v1`'s model answers from the cache (433 hits,
0 misses) and only re-validates them with `extraction.ocr_quote_max_error_rate: 0.10`. Scored on
answer keys `cpap-ds-v3.1`. Results files:
[`field-eval-dev-llm-extract-v1-cpap-ds-v3.1.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-llm-extract-v1-cpap-ds-v3.1.json)
(exact grounding) and
[`field-eval-dev-llm-extract-v1-ocr-approx-cpap-ds-v3.1.json`](../../results/medicare-dme-mac-cpap-v1.2/field-eval-dev-llm-extract-v1-ocr-approx-cpap-ds-v3.1.json)
(approximate on OCR pages).

| Measure | Exact grounding | Approximate on OCR pages |
|---|---|---|
| Value precision | 0.972 | 0.972 |
| Value recall | 0.795 | 0.805 (CI 0.786–0.822) |
| Value F1 | 0.874 | 0.881 (CI 0.868–0.892) |
| F1 scanned / text layer | 0.831 / 0.893 | 0.853 / 0.893 |
| Exact-match F1 | 0.728 | 0.733 |
| Evidence quote correct | 0.997 | 0.996 |
| Correct values (TP) | 1649 | 1670 |
| Rejected as `ungrounded` | 30 | 8 |

- 22 values were located approximately, all on scanned pages: 21 kept, all 21 correct against the
  answer key; 1 rejected afterwards by the value-in-quote check against the page text.
- Text-layer results are unchanged, as designed (exact grounding only there).
- No `approximate_quote_ambiguous` rejections occurred on dev.
- The F1 gain (0.007) is within the overlap of the two intervals; the useful reading is that the
  change recovered 21 correct values and added no wrong ones on dev.

From here on, runs use the 0.10 rate (settings.yaml); step 4 (prompt `extract-v2`) is compared
against the approximate-grounding v1 numbers above, so the prompt's effect is not mixed with this
change.

Limits: same as every report (template author wrote baseline and prompts; dev and test share
templates). The regex baseline copies its quotes from the page text, so this change cannot affect it.
