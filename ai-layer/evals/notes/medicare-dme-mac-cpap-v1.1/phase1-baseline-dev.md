# Phase 1 error analysis: regex baseline on dev (2026-11-19)

Run: `baseline-regex-v1`, dataset `cpap-ds-v2`, dev split (96 cases, 768 criteria), checklist `cpap-v1.1`.
Results: [`evals/results/medicare-dme-mac-cpap-v1.1/baseline-regex-dev-cpap-ds-v2.json`](../../results/medicare-dme-mac-cpap-v1.1/baseline-regex-dev-cpap-ds-v2.json). Deterministic, one run.
Test split not scored. v2 relabelled the three dev no-diagnosis cases from missing to unclear;
the false-"met" count is unchanged (they were false "met" under both labels).

| Metric | Value | 95% CI (bootstrap over cases) |
|---|---|---|
| False-"met" rate (safety) | 0.176 | 0.126 – 0.225 |
| Recall on "missing" | 0.859 | 0.808 – 0.909 |
| Macro-F1 (met/missing/unclear) | 0.618 | 0.607 – 0.630 |
| Case complete/incomplete accuracy | 0.729 | 0.635 – 0.812 |
| Cases with every criterion correct | 0.552 | 0.448 – 0.646 |

## Where the 29 false "met" verdicts come from

| Criterion | False met | Cause |
|---|---|---|
| CPAP-05 | 10 | Keyword match ignores negation ("denies EDS…") and family history ("father with hypertension") |
| CPAP-01 | 8 | Dates ignored (evaluation after test: 5); undated note treated as met (3) |
| CPAP-00 | 6 | "OSA" found in "No obstructive sleep apnea" (gold missing, 3) and in "suspected OSA" with no stated diagnosis (gold unclear, 3) |
| CPAP-02 | 3 | "Ordered by:" line present even when the signature is missing |
| CPAP-03 | 2 | "Type IV" matched without checking the 3-channel minimum |

Every negation, family-history and evaluation-after-test criterion was wrong (0/8, 0/5, 0/5).
The baseline never abstains, so all 23 gold "unclear" criteria are wrong (unclear F1 = 0), which caps macro-F1.

## What this tells the next phase

- The full system has to beat 0.176 false-"met" mainly on negation, family history, date ordering and
  ambiguity; thresholds (CPAP-04, CPAP-06, CPAP-07) are already handled by plain rules.
- **Dataset weakness:** messy formatting barely hurts the baseline (92/96 messy-case criteria correct).
  The messy variants are too regular to test robustness. Consider harder formatting in `cpap-ds-v2`
  (OCR-style breaks, tables, abbreviations without labels) before scoring the test set.
- Targets for the two primary metrics are still open (set after this first baseline, per the handoff).
