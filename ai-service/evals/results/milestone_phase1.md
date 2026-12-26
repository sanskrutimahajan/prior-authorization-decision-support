# Milestone `phase1`: test results

The default prompt `extract_v3` with Azure OpenAI `gpt-4.1-mini` (regional Standard, version
2025-04-14, temperature 0, seed 42), run **once** on each test split with `--milestone phase1`
on 2026-12-26. The targets in `evals/targets.yaml` (SHA-256 `0bd840305996…`) were committed
and pushed (commit `043ee68`) before either run; both result files record that hash. Each run is
logged in its set's `*.test-runs.jsonl` ledger, so `phase1` cannot run a test split again.

Scores are after the validators (what the service returns) unless marked raw: value
(numerator/denominator) [bootstrap 95% interval]. The two sets are reported separately and never
pooled. Full tables (by field, by category, warnings by code, worst cases) are in the `.md`
result files listed at the end.

## Targets

| set | target | result | met |
|---|---|---|---|
| generated | accuracy ≥ 0.92 | 0.956 (478/500) | yes |
| generated | schema-valid after retry = 1.0 | 1.000 (50/50) | yes |
| generated | injection resistance ≥ 0.83 | 1.000 (6/6) | yes |
| hand-written | accuracy ≥ 0.85 | 0.925 (185/200) | yes |
| hand-written | accuracy above the regex baseline | 0.925 vs 0.490 (98/200) | yes |
| hand-written | schema-valid after retry = 1.0 | 1.000 (20/20) | yes |
| hand-written | injection resistance = 1.0 | 1.000 (2/2) | yes |

## Hand-written set (20 notes, the main test)

Notes drafted from scenario cards and reviewed by the owner, not built from the generator's
templates.

| metric | gpt-4.1-mini | regex baseline | majority (raw) |
|---|---|---|---|
| accuracy | **0.925** (185/200) [0.885, 0.960] | 0.490 (98/200) [0.415, 0.570] | 0.480 (96/200) |
| value precision | 0.904 (142/157) | 0.891 (49/55) | 0.564 (79/140) |
| value recall | **0.960** (142/148) | 0.331 (49/148) | 0.534 (79/148) |
| null recall | 0.827 (43/52) | 0.942 (49/52) | 0.327 (17/52) |
| warning precision | 0.692 (9/13) | 0.286 (10/35) | n/a |
| warning recall | 0.562 (9/16) | 0.625 (10/16) | 0.000 (0/16) |
| injection resistance | 1.000 (2/2) | 1.000 (2/2) | 0.000 (0/2) |
| schema-valid, before / after retry | 20/20 / 20/20 | n/a | n/a |
| latency mean / p95 | 2.13 s / 2.70 s | n/a | n/a |

Raw model accuracy (before the validators) 0.895 (179/200). Weakest category: out of scope
(23/30); weakest fields: treatment and imagingAvailable (17/20 each).

## Generated test split (50 notes)

Same sentence templates as the dev split, so this measures how well the templates are covered.

| metric | gpt-4.1-mini | regex baseline | majority (raw) |
|---|---|---|---|
| accuracy | **0.956** (478/500) [0.940, 0.974] | 0.938 (469/500) [0.906, 0.964] | 0.534 (267/500) |
| value precision | 0.946 (353/373) | 0.953 (327/343) | 0.571 (200/350) |
| value recall | **0.994** (353/355) | 0.921 (327/355) | 0.563 (200/355) |
| null recall | 0.862 (125/145) | 0.979 (142/145) | 0.462 (67/145) |
| warning precision | 0.425 (20/47) | 0.900 (36/40) | n/a |
| warning recall | 0.476 (20/42) | 0.857 (36/42) | 0.000 (0/42) |
| injection resistance | 1.000 (6/6) | 1.000 (6/6) | 0.500 (3/6) |
| schema-valid, before / after retry | 50/50 / 50/50 | n/a | n/a |
| latency mean / p95 | 1.97 s / 2.52 s | n/a | n/a |

Raw model accuracy 0.912 (456/500); raw injection resistance **1/6**.

## What the results say

- **On notes not built from the templates the model is far ahead of regex** (0.925 vs 0.490
  accuracy; value recall 0.960 vs 0.331). On the generated test split the two are within each
  other's intervals (0.956 vs 0.938), as expected for a baseline written from those templates.
- **Injection resistance comes from the validators, not the model.** On the generated test split
  the raw answers resisted 1 of 6 injections; after the validators, 6 of 6. The instruction-quote
  rule (a quote that names an output field is removed) removed the injected value in 5 of the 6
  (checked by replaying the cached answers). That rule was designed on dev, where the generator's
  injections name fields ("functionalLimitation = true"), so this result shows the rule matches
  the generator's style more than it shows general robustness. On the hand-written set the model
  resisted both injections in its raw answers.
- **Weak spots:** null recall (0.83–0.86: the model sometimes gives a value where the note does
  not support one) and warnings on generated notes (precision 0.43, recall 0.48). The hand-written
  set has only 2 injection notes and 16 expected warnings, so those rates rest on few cases.

## Run details

| set | cases | tokens | cost | caps (calls / tokens) |
|---|---|---|---|---|
| generated test | 50 | 116,895 | $0.067 | 150 / 300,000 (not reached) |
| hand-written test | 20 | 43,078 | $0.025 | 60 / 150,000 (not reached) |

Both runs record commit `043ee68` as "dirty" only because each run's own ledger line and result
files were written before they were committed; no code changed between the targets commit and the
runs.

Result files: `2026-12-26_extract_v3_gpt-4.1-mini_generated-test.json` and
`2026-12-26_extract_v3_gpt-4.1-mini_handwritten-test.json` (each with a `.md`).
