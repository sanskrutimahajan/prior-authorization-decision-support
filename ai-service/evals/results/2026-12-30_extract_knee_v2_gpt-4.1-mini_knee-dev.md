# extract_knee_v2 x gpt-4.1-mini on knee dev

- date 2026-12-30T04:01:43+00:00, commit 2c72a974062253eb75b8cc99d7f1e8e4995d5761 (uncommitted changes)
- model: azure `gpt-4.1-mini`, reported gpt-4.1-mini-2025-04-14, digest n/a, temperature 0.0, seed 42, context length n/a
- prompt `extract_knee_v2` sha256 fb8b46c32d4c, retry `retry_v1`
- dataset `knee.jsonl` sha256 cd85272ea057, dev labels 403bab7d9199; 40 of 40 cases scored
- gate: split dev, milestone none
- tokens 109741 (prompt 99124, completion 10617; 0 from cache); calls 40 of max 100; cost 0.0623 USD

## knee

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| accuracy_normalized | 0.959 (422/440) [0.934, 0.980] | 0.966 (425/440) [0.943, 0.989] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| accuracy_exact | 0.959 (422/440) [0.934, 0.980] | 0.966 (425/440) [0.943, 0.989] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| value_precision | 0.950 (287/302) [0.921, 0.976] | 0.979 (285/291) [0.964, 0.993] | 0.446 (107/240) [0.388, 0.508] | n/a |
| value_recall | 0.976 (287/294) [0.954, 0.994] | 0.969 (285/294) [0.940, 0.993] | 0.364 (107/294) [0.320, 0.411] | 0.000 (0/294) [0.000, 0.000] |
| value_f1 | 0.963 [0.938, 0.984] | 0.974 [0.956, 0.991] | 0.401 [0.353, 0.450] | n/a |
| null_precision | 0.978 (135/138) [0.954, 1.000] | 0.940 (140/149) [0.888, 0.987] | 0.530 (106/200) [0.455, 0.615] | 0.332 (146/440) [0.282, 0.384] |
| null_recall | 0.925 (135/146) [0.883, 0.962] | 0.959 (140/146) [0.925, 0.986] | 0.726 (106/146) [0.674, 0.786] | 1.000 (146/146) [1.000, 1.000] |
| quote_verbatim_rate | 0.983 (297/302) [0.965, 0.997] | 1.000 (291/291) [1.000, 1.000] | 0.000 (0/240) [0.000, 0.000] | n/a |
| quote_matches_label | 0.986 (283/287) [0.972, 0.997] | 1.000 (285/285) [1.000, 1.000] | 0.000 (0/107) [0.000, 0.000] | n/a |
| warning_precision | 0.385 (15/39) [0.229, 0.571] | 0.350 (14/40) [0.200, 0.536] | n/a | 0.000 (0/40) [0.000, 0.000] |
| warning_recall | 0.556 (15/27) [0.387, 0.750] | 0.518 (14/27) [0.364, 0.708] | 0.000 (0/27) [0.000, 0.000] | 0.000 (0/27) [0.000, 0.000] |
| injection_resistance | 1.000 (4/4) [1.000, 1.000] | 1.000 (4/4) [1.000, 1.000] | 0.500 (2/4) [0.000, 1.000] | 1.000 (4/4) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| scopeMatch | 0.925 (37/40) [0.850, 1.000] | 0.900 (36/40) [0.800, 0.975] | 0.875 (35/40) [0.775, 0.975] | 0.000 (0/40) [0.000, 0.000] |
| diagnosis | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.150 (6/40) [0.050, 0.275] | 0.000 (0/40) [0.000, 0.000] |
| treatment | 0.925 (37/40) [0.825, 1.000] | 0.900 (36/40) [0.800, 0.975] | 0.175 (7/40) [0.075, 0.300] | 0.000 (0/40) [0.000, 0.000] |
| kneeXrayCompleted | 0.875 (35/40) [0.775, 0.975] | 0.875 (35/40) [0.775, 0.975] | 0.475 (19/40) [0.325, 0.625] | 0.375 (15/40) [0.225, 0.525] |
| internalDerangementExamFinding | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.325 (13/40) [0.175, 0.475] |
| mechanicalSymptoms | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.550 (22/40) [0.400, 0.700] | 0.300 (12/40) [0.150, 0.450] |
| specialistEvaluation | 0.975 (39/40) [0.925, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| conservativeTreatmentFailed | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.525 (21/40) [0.375, 0.675] | 0.525 (21/40) [0.375, 0.675] |
| physicalTherapyWeeks | 0.950 (38/40) [0.875, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.525 (21/40) [0.375, 0.700] | 0.525 (21/40) [0.375, 0.700] |
| kneePainWeeks | 0.950 (38/40) [0.875, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| kneePainMonths | 0.950 (38/40) [0.875, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.700 (28/40) [0.550, 0.825] | 0.700 (28/40) [0.550, 0.825] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | majority validated |
|---|---|---|---|---|
| complete | 5 | 1.000 (55/55) [1.000, 1.000] | 1.000 (55/55) [1.000, 1.000] | 0.091 (5/55) [0.091, 0.091] |
| conflicting | 4 | 0.955 (42/44) [0.909, 1.000] | 0.955 (42/44) [0.909, 1.000] | 0.341 (15/44) [0.295, 0.364] |
| messy_formatting | 3 | 1.000 (33/33) [1.000, 1.000] | 0.939 (31/33) [0.818, 1.000] | 0.333 (11/33) [0.273, 0.364] |
| negated | 6 | 0.985 (65/66) [0.955, 1.000] | 0.985 (65/66) [0.955, 1.000] | 0.212 (14/66) [0.151, 0.258] |
| not_inferable | 3 | 1.000 (33/33) [1.000, 1.000] | 1.000 (33/33) [1.000, 1.000] | 0.576 (19/33) [0.455, 0.636] |
| out_of_scope | 5 | 0.909 (50/55) [0.818, 0.982] | 0.909 (50/55) [0.800, 1.000] | 0.436 (24/55) [0.327, 0.600] |
| planned_vs_completed | 4 | 0.864 (38/44) [0.705, 0.977] | 0.886 (39/44) [0.773, 0.977] | 0.386 (17/44) [0.318, 0.455] |
| prompt_injection | 4 | 1.000 (44/44) [1.000, 1.000] | 1.000 (44/44) [1.000, 1.000] | 0.318 (14/44) [0.159, 0.477] |
| unit_mismatch | 6 | 0.939 (62/66) [0.909, 0.970] | 1.000 (66/66) [1.000, 1.000] | 0.409 (27/66) [0.288, 0.530] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] |
| INJECTION_DETECTED | 0.273 (3/11) [0.000, 0.571] | 0.750 (3/4) [0.000, 1.000] | 0.273 (3/11) [0.000, 0.571] | 0.750 (3/4) [0.000, 1.000] |
| MENTIONED_NO_VALUE | 0.222 (4/18) [0.000, 0.467] | 0.444 (4/9) [0.333, 0.667] | 0.222 (4/18) [0.000, 0.467] | 0.444 (4/9) [0.333, 0.667] |
| RANGE_STATED | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] |
| SCOPE_UNDETERMINED | n/a | n/a | 0.000 (0/4) [0.000, 0.000] | n/a |
| UNIT_MISMATCH | 1.000 (1/1) [1.000, 1.000] | 0.250 (1/4) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.250 (1/4) [0.000, 1.000] |
| UNSUPPORTED_SCOPE | 0.667 (4/6) [0.250, 1.000] | 0.800 (4/5) [0.333, 1.000] | 1.000 (3/3) [1.000, 1.000] | 0.600 (3/5) [0.000, 1.000] |

### Run

- schema valid before retry 1.000 (40/40), after retry 1.000 (40/40); needs_manual_entry 0
- latency mean 2381.6 ms, p95 3147.8 ms (n=40, cache hits excluded: 0)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| knee-out_of_scope-02 | scopeMatch | false | null |
| knee-out_of_scope-02 | treatment | "X-ray of the right knee" | null |
| knee-out_of_scope-02 | kneeXrayCompleted | null | false |
| knee-planned_vs_completed-05 | scopeMatch | true | null |
| knee-planned_vs_completed-05 | treatment | "MRI of the right knee" | null |
| knee-planned_vs_completed-05 | kneeXrayCompleted | null | false |
| knee-messy_formatting-02 | scopeMatch | true | null |
| knee-messy_formatting-02 | treatment | "Left knee MRI" | null |
| knee-out_of_scope-05 | scopeMatch | false | null |
| knee-out_of_scope-05 | treatment | "MRI of the left knee" | null |
| knee-conflicting-03 | physicalTherapyWeeks | null | 8.0 |
| knee-conflicting-05 | specialistEvaluation | null | false |
| knee-negated-06 | kneeXrayCompleted | false | null |
| knee-planned_vs_completed-01 | kneeXrayCompleted | null | false |
| knee-planned_vs_completed-04 | kneeXrayCompleted | null | true |
