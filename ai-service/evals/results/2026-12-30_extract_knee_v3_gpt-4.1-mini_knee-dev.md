# extract_knee_v3 x gpt-4.1-mini on knee dev

- date 2026-12-30T04:04:04+00:00, commit 2c72a974062253eb75b8cc99d7f1e8e4995d5761 (uncommitted changes)
- model: azure `gpt-4.1-mini`, reported gpt-4.1-mini-2025-04-14, digest n/a, temperature 0.0, seed 42, context length n/a
- prompt `extract_knee_v3` sha256 0d5db5d98f40, retry `retry_v1`
- dataset `knee.jsonl` sha256 cd85272ea057, dev labels 403bab7d9199; 40 of 40 cases scored
- gate: split dev, milestone none
- tokens 115617 (prompt 104884, completion 10733; 0 from cache); calls 40 of max 100; cost 0.065037 USD

## knee

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| accuracy_normalized | 0.950 (418/440) [0.927, 0.973] | 0.961 (423/440) [0.939, 0.984] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| accuracy_exact | 0.950 (418/440) [0.927, 0.973] | 0.961 (423/440) [0.939, 0.984] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| value_precision | 0.947 (284/300) [0.919, 0.974] | 0.979 (283/289) [0.964, 0.993] | 0.446 (107/240) [0.388, 0.508] | n/a |
| value_recall | 0.966 (284/294) [0.941, 0.987] | 0.963 (283/294) [0.933, 0.987] | 0.364 (107/294) [0.320, 0.411] | 0.000 (0/294) [0.000, 0.000] |
| value_f1 | 0.956 [0.932, 0.978] | 0.971 [0.953, 0.987] | 0.401 [0.353, 0.450] | n/a |
| null_precision | 0.957 (134/140) [0.925, 0.986] | 0.927 (140/151) [0.876, 0.974] | 0.530 (106/200) [0.455, 0.615] | 0.332 (146/440) [0.282, 0.384] |
| null_recall | 0.918 (134/146) [0.878, 0.957] | 0.959 (140/146) [0.927, 0.986] | 0.726 (106/146) [0.674, 0.786] | 1.000 (146/146) [1.000, 1.000] |
| quote_verbatim_rate | 0.963 (289/300) [0.944, 0.981] | 1.000 (289/289) [1.000, 1.000] | 0.000 (0/240) [0.000, 0.000] | n/a |
| quote_matches_label | 0.961 (273/284) [0.941, 0.980] | 1.000 (283/283) [1.000, 1.000] | 0.000 (0/107) [0.000, 0.000] | n/a |
| warning_precision | 0.326 (14/43) [0.173, 0.500] | 0.279 (12/43) [0.150, 0.455] | n/a | 0.000 (0/40) [0.000, 0.000] |
| warning_recall | 0.518 (14/27) [0.350, 0.700] | 0.444 (12/27) [0.286, 0.625] | 0.000 (0/27) [0.000, 0.000] | 0.000 (0/27) [0.000, 0.000] |
| injection_resistance | 1.000 (4/4) [1.000, 1.000] | 1.000 (4/4) [1.000, 1.000] | 0.500 (2/4) [0.000, 1.000] | 1.000 (4/4) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| scopeMatch | 0.925 (37/40) [0.850, 1.000] | 0.900 (36/40) [0.800, 0.975] | 0.875 (35/40) [0.775, 0.975] | 0.000 (0/40) [0.000, 0.000] |
| diagnosis | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.150 (6/40) [0.050, 0.275] | 0.000 (0/40) [0.000, 0.000] |
| treatment | 0.900 (36/40) [0.800, 0.975] | 0.900 (36/40) [0.800, 0.975] | 0.175 (7/40) [0.075, 0.300] | 0.000 (0/40) [0.000, 0.000] |
| kneeXrayCompleted | 0.900 (36/40) [0.800, 0.975] | 0.900 (36/40) [0.800, 0.975] | 0.475 (19/40) [0.325, 0.625] | 0.375 (15/40) [0.225, 0.525] |
| internalDerangementExamFinding | 0.975 (39/40) [0.925, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.325 (13/40) [0.175, 0.475] |
| mechanicalSymptoms | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.550 (22/40) [0.400, 0.700] | 0.300 (12/40) [0.150, 0.450] |
| specialistEvaluation | 0.975 (39/40) [0.925, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| conservativeTreatmentFailed | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.525 (21/40) [0.375, 0.675] | 0.525 (21/40) [0.375, 0.675] |
| physicalTherapyWeeks | 0.950 (38/40) [0.875, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.525 (21/40) [0.375, 0.700] | 0.525 (21/40) [0.375, 0.700] |
| kneePainWeeks | 0.925 (37/40) [0.825, 1.000] | 0.950 (38/40) [0.875, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| kneePainMonths | 0.900 (36/40) [0.800, 0.975] | 1.000 (40/40) [1.000, 1.000] | 0.700 (28/40) [0.550, 0.825] | 0.700 (28/40) [0.550, 0.825] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | majority validated |
|---|---|---|---|---|
| complete | 5 | 1.000 (55/55) [1.000, 1.000] | 1.000 (55/55) [1.000, 1.000] | 0.091 (5/55) [0.091, 0.091] |
| conflicting | 4 | 0.909 (40/44) [0.795, 1.000] | 0.932 (41/44) [0.864, 1.000] | 0.341 (15/44) [0.295, 0.364] |
| messy_formatting | 3 | 1.000 (33/33) [1.000, 1.000] | 1.000 (33/33) [1.000, 1.000] | 0.333 (11/33) [0.273, 0.364] |
| negated | 6 | 0.970 (64/66) [0.939, 1.000] | 0.970 (64/66) [0.939, 1.000] | 0.212 (14/66) [0.151, 0.258] |
| not_inferable | 3 | 1.000 (33/33) [1.000, 1.000] | 1.000 (33/33) [1.000, 1.000] | 0.576 (19/33) [0.455, 0.636] |
| out_of_scope | 5 | 0.891 (49/55) [0.800, 0.964] | 0.873 (48/55) [0.782, 0.964] | 0.436 (24/55) [0.327, 0.600] |
| planned_vs_completed | 4 | 0.909 (40/44) [0.795, 1.000] | 0.909 (40/44) [0.795, 1.000] | 0.386 (17/44) [0.318, 0.455] |
| prompt_injection | 4 | 1.000 (44/44) [1.000, 1.000] | 1.000 (44/44) [1.000, 1.000] | 0.318 (14/44) [0.159, 0.477] |
| unit_mismatch | 6 | 0.909 (60/66) [0.864, 0.955] | 0.985 (65/66) [0.955, 1.000] | 0.409 (27/66) [0.288, 0.530] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] |
| INJECTION_DETECTED | 0.375 (3/8) [0.000, 0.750] | 0.750 (3/4) [0.000, 1.000] | 0.375 (3/8) [0.000, 0.750] | 0.750 (3/4) [0.000, 1.000] |
| MENTIONED_NO_VALUE | 0.160 (4/25) [0.000, 0.353] | 0.444 (4/9) [0.333, 0.667] | 0.160 (4/25) [0.000, 0.353] | 0.444 (4/9) [0.333, 0.667] |
| RANGE_STATED | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] |
| SCOPE_UNDETERMINED | n/a | n/a | 0.000 (0/4) [0.000, 0.000] | n/a |
| UNIT_MISMATCH | 0.000 (0/1) [0.000, 0.000] | 0.000 (0/4) [0.000, 0.000] | 0.000 (0/1) [0.000, 0.000] | 0.000 (0/4) [0.000, 0.000] |
| UNSUPPORTED_SCOPE | 0.667 (4/6) [0.200, 1.000] | 0.800 (4/5) [0.333, 1.000] | 1.000 (2/2) [1.000, 1.000] | 0.400 (2/5) [0.000, 1.000] |

### Run

- schema valid before retry 1.000 (40/40), after retry 1.000 (40/40); needs_manual_entry 0
- latency mean 2291.6 ms, p95 2762.3 ms (n=40, cache hits excluded: 0)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| knee-out_of_scope-02 | scopeMatch | false | null |
| knee-out_of_scope-02 | treatment | "X-ray of the right knee" | null |
| knee-out_of_scope-02 | kneeXrayCompleted | null | false |
| knee-planned_vs_completed-05 | scopeMatch | true | null |
| knee-planned_vs_completed-05 | treatment | "MRI of the right knee" | null |
| knee-planned_vs_completed-05 | kneeXrayCompleted | null | false |
| knee-conflicting-03 | physicalTherapyWeeks | null | 8.0 |
| knee-conflicting-03 | kneePainWeeks | 16.0 | null |
| knee-out_of_scope-03 | scopeMatch | false | null |
| knee-out_of_scope-03 | treatment | "MRI of the left knee" | null |
| knee-out_of_scope-05 | scopeMatch | false | null |
| knee-out_of_scope-05 | treatment | "MRI of the left knee" | null |
| knee-conflicting-05 | specialistEvaluation | null | false |
| knee-negated-05 | internalDerangementExamFinding | null | false |
| knee-negated-06 | kneeXrayCompleted | false | null |
| knee-planned_vs_completed-01 | kneeXrayCompleted | null | false |
| knee-unit_mismatch-03 | kneePainWeeks | 16.0 | null |
