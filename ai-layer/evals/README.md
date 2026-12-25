# Evals

Quality measurement, kept separate from tests (tests check code correctness; evals measure quality).
Headline metrics: field precision, recall and F1 for extraction; false-"met" rate (safety) and recall on
"missing" (usefulness) for verdicts once they exist. Bootstrap 95% CIs over cases. The test split is scored
once per milestone in one run, after a 10-case determinism check without the cache (ADR 008 amendment).
Summaries are committed as JSON and compared with the last baseline. Contents: the criterion-level regex
baseline (pack v1.1), and for pack v1.2 the ingest quality, extraction and field-level results, and the
prompt-tuning log.
