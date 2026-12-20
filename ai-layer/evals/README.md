# Evals

Quality measurement, kept separate from tests (tests check code correctness; evals measure quality).
Headline metrics: false-"met" rate (safety) and recall on "missing" (usefulness), with bootstrap 95% CIs
and three runs per test-set score. Summaries are committed as JSON and compared with the last baseline.
First content: the keyword/regex baseline (Phase 1).
