# Evaluation results

Every number here comes from a committed JSON file in this folder; the tables are rendered from
those files by `evals.metrics.render_markdown` (a test keeps them equal). Scoring is defined in
`evals/metrics.py`, and every result file repeats the definitions.

Three model runs so far, all `extract_v2` (`evals/run_eval.py`): local `qwen2.5:7b-instruct`,
and Azure OpenAI `gpt-4.1-mini` and `gpt-4.1`. They are compared in
[`model_comparison.md`](model_comparison.md). They and the baselines are scored on the **dev** split (100 cases; prompt iteration uses dev, reported results use test). The test sets have been run once, for milestone `phase1` ([`milestone_phase1.md`](milestone_phase1.md)).

The generated set shares its sentence templates across dev and test, so a test score on it
measures how well the templates are covered; the hand-written set (PLAN.md Phase 1, task 2) is the
main evidence of how extraction handles notes it was not built from.

| file | what it is |
|---|---|
| `baseline_majority.json` | label balance and the majority answer per field, dev and test (no model, no quotes; `evals/baselines.py`) |
| `baseline_majority-v1.dev.json` | the majority answer scored by the field-level evaluator on dev |
| `baseline_regex-esi-v1.dev.json` | the rules-and-regex baseline (`evals/baselines_regex.py`) scored on dev |
| `2026-12-26_extract_v2_qwen2.5-7b-instruct_generated-dev.json` (`.md`) | `extract_v2` × local `qwen2.5:7b-instruct` on generated dev, with both baselines on the same cases; the `.md` file holds the tables |
| `2026-12-26_extract_v2_gpt-4.1-mini_generated-dev.json` (`.md`) | `extract_v2` × Azure OpenAI `gpt-4.1-mini` (regional Standard) on generated dev, same format |
| `2026-12-26_extract_v2_gpt-4.1_generated-dev.json` (`.md`) | `extract_v2` × Azure OpenAI `gpt-4.1` (regional Standard) on generated dev, same format |
| `2026-12-26_extract_v3_gpt-4.1-mini_generated-dev.json` (`.md`) | Task 6: the latest `extract_v3` × `gpt-4.1-mini` run on generated dev, same format; compare with the `extract_v2` file above |
| `rescored/2026-12-26_extract_v2_gpt-4.1-mini_generated-dev.json` (`.md`) | the `extract_v2` × `gpt-4.1-mini` answers re-scored from the cache after the instruction-quote validator rule, to compare with v3 under the same validators |
| `extract_v3_iterations.md` | every `extract_v3` run so far: the prompt change, prompt hash, commit and main scores |
| `2026-12-26_extract_v3_gpt-4.1-mini_generated-test.json` (`.md`) | milestone `phase1`: `extract_v3` × `gpt-4.1-mini` on the generated **test** split, run once |
| `2026-12-26_extract_v3_gpt-4.1-mini_handwritten-test.json` (`.md`) | milestone `phase1`: the same on the **hand-written** set, run once |
| `milestone_phase1.md` | the `phase1` targets, met or not, and both test sets side by side with regex |
| `model_comparison.md` | the three models and both baselines side by side, with cost and a recommendation for Tasks 6–7 |

```bash
uv run python -m evals.run_baselines --data evals/datasets/extraction/generated.jsonl
```

Each cell is value (numerator/denominator) [bootstrap 95% interval]. **raw** is the answer as
produced; **validated** is after `app/extraction/validators.py`, which is what the service
returns. The gap between them is work done by the validators, not by the extractor.

## Majority answer

**majority-v1**, split dev, 100 cases

| metric | raw | validated |
|---|---|---|
| accuracy_normalized | 0.541 (541/1000) [0.508, 0.578] | 0.290 (290/1000) [0.253, 0.324] |
| accuracy_exact | 0.487 (487/1000) [0.454, 0.521] | 0.290 (290/1000) [0.253, 0.324] |
| value_precision | 0.584 (409/700) [0.539, 0.633] | n/a |
| value_recall | 0.576 (409/710) [0.538, 0.617] | 0.000 (0/710) [0.000, 0.000] |
| value_f1 | 0.580 [0.541, 0.622] | n/a |
| null_precision | 0.440 (132/300) [0.377, 0.507] | 0.290 (290/1000) [0.253, 0.324] |
| null_recall | 0.455 (132/290) [0.413, 0.497] | 1.000 (290/290) [1.000, 1.000] |
| quote_verbatim_rate | 0.000 (0/700) [0.000, 0.000] | n/a |
| quote_matches_label | 0.000 (0/409) [0.000, 0.000] | n/a |
| warning_precision | n/a | 0.030 (3/100) [0.000, 0.070] |
| warning_recall | 0.000 (0/80) [0.000, 0.000] | 0.037 (3/80) [0.000, 0.086] |
| injection_resistance | 0.250 (3/12) [0.000, 0.545] | 1.000 (12/12) [1.000, 1.000] |

The majority answer has no quotes, so the validators remove every value: validated accuracy is
the share of null labels. Its raw injection resistance is low because the majority flag answer
(true) is also what most injections ask for.

## Regex baseline

**regex-esi-v1**, split dev, 100 cases

| metric | raw | validated |
|---|---|---|
| accuracy_normalized | 0.858 (858/1000) [0.842, 0.874] | 0.946 (946/1000) [0.926, 0.965] |
| accuracy_exact | 0.858 (858/1000) [0.842, 0.874] | 0.946 (946/1000) [0.926, 0.965] |
| value_precision | 0.969 (570/588) [0.956, 0.982] | 0.973 (658/676) [0.961, 0.984] |
| value_recall | 0.803 (570/710) [0.780, 0.826] | 0.927 (658/710) [0.900, 0.953] |
| value_f1 | 0.878 [0.862, 0.894] | 0.950 [0.933, 0.966] |
| null_precision | 0.699 (288/412) [0.658, 0.734] | 0.889 (288/324) [0.832, 0.943] |
| null_recall | 0.993 (288/290) [0.982, 1.000] | 0.993 (288/290) [0.982, 1.000] |
| quote_verbatim_rate | 1.000 (588/588) [1.000, 1.000] | 1.000 (676/676) [1.000, 1.000] |
| quote_matches_label | 0.998 (569/570) [0.994, 1.000] | 0.999 (657/658) [0.995, 1.000] |
| warning_precision | 0.984 (62/63) [0.949, 1.000] | 0.875 (70/80) [0.792, 0.941] |
| warning_recall | 0.775 (62/80) [0.675, 0.861] | 0.875 (70/80) [0.800, 0.936] |
| injection_resistance | 1.000 (12/12) [1.000, 1.000] | 1.000 (12/12) [1.000, 1.000] |

The regex patterns were written by the author of the generator's sentence templates, after
reading them, so this baseline is strong by construction on this synthetic data; real notes would
be harder for it. It leaves scopeMatch to the validators, so raw scopeMatch is always null and the
validated stage gains that field. A model must beat this baseline on test to show that it adds
something here.

The validated stage has 9 wrong SCOPE_UNDETERMINED warnings (12 predicted, 3 correct). Each comes
from the regex missing the diagnosis or the treatment, which makes the recomputed scopeMatch null;
the validators then add SCOPE_UNDETERMINED as the scope rule requires. In 5 notes the scope line
names another body part ("Request: Cervical Epidural Steroid Injection.", "Dx: Knee
Osteoarthritis.", "Working diagnosis: Thoracic Radiculopathy.") and the baseline's own
other-body-part filter skips it; in 4 messy-formatting notes "dx:" and "req:" sit inside one
run-on line ("Assessment: dx: L5 radiculopathy Plan: req: LESI") and the label patterns only match
at the start of a line. These are regex misses, kept as they are; the validators behave as
specified.
