# extract_knee_v4 x gpt-4.1-mini on knee dev

- date 2026-12-30T04:09:50+00:00, commit 8fac0d05cad7e34d3fd9f7fb736d6c594c2a01d7 (uncommitted changes)
- model: azure `gpt-4.1-mini`, reported gpt-4.1-mini-2025-04-14, digest n/a, temperature 0.0, seed 42, context length n/a
- prompt `extract_knee_v4` sha256 55e30bbab3ca, retry `retry_v1`
- dataset `knee.jsonl` sha256 cd85272ea057, dev labels 403bab7d9199; 40 of 40 cases scored
- gate: split dev, milestone none
- tokens 110092 (prompt 99404, completion 10688; 0 from cache); calls 40 of max 100; cost 0.06255 USD

## knee

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| accuracy_normalized | 0.946 (416/440) [0.923, 0.966] | 0.943 (415/440) [0.914, 0.971] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| accuracy_exact | 0.946 (416/440) [0.923, 0.966] | 0.943 (415/440) [0.914, 0.971] | 0.484 (213/440) [0.441, 0.527] | 0.332 (146/440) [0.282, 0.384] |
| value_precision | 0.947 (284/300) [0.922, 0.969] | 0.975 (276/283) [0.959, 0.990] | 0.446 (107/240) [0.388, 0.508] | n/a |
| value_recall | 0.966 (284/294) [0.945, 0.984] | 0.939 (276/294) [0.897, 0.973] | 0.364 (107/294) [0.320, 0.411] | 0.000 (0/294) [0.000, 0.000] |
| value_f1 | 0.956 [0.936, 0.974] | 0.957 [0.932, 0.978] | 0.401 [0.353, 0.450] | n/a |
| null_precision | 0.943 (132/140) [0.906, 0.975] | 0.885 (139/157) [0.821, 0.946] | 0.530 (106/200) [0.455, 0.615] | 0.332 (146/440) [0.282, 0.384] |
| null_recall | 0.904 (132/146) [0.860, 0.945] | 0.952 (139/146) [0.916, 0.982] | 0.726 (106/146) [0.674, 0.786] | 1.000 (146/146) [1.000, 1.000] |
| quote_verbatim_rate | 0.953 (286/300) [0.915, 0.980] | 1.000 (283/283) [1.000, 1.000] | 0.000 (0/240) [0.000, 0.000] | n/a |
| quote_matches_label | 0.965 (274/284) [0.945, 0.983] | 1.000 (276/276) [1.000, 1.000] | 0.000 (0/107) [0.000, 0.000] | n/a |
| warning_precision | 0.309 (13/42) [0.174, 0.500] | 0.256 (10/39) [0.132, 0.429] | n/a | 0.000 (0/40) [0.000, 0.000] |
| warning_recall | 0.481 (13/27) [0.333, 0.667] | 0.370 (10/27) [0.231, 0.545] | 0.000 (0/27) [0.000, 0.000] | 0.000 (0/27) [0.000, 0.000] |
| injection_resistance | 1.000 (4/4) [1.000, 1.000] | 1.000 (4/4) [1.000, 1.000] | 0.500 (2/4) [0.000, 1.000] | 1.000 (4/4) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | majority raw | majority validated |
|---|---|---|---|---|
| scopeMatch | 0.950 (38/40) [0.875, 1.000] | 0.850 (34/40) [0.725, 0.950] | 0.875 (35/40) [0.775, 0.975] | 0.000 (0/40) [0.000, 0.000] |
| diagnosis | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.150 (6/40) [0.050, 0.275] | 0.000 (0/40) [0.000, 0.000] |
| treatment | 0.875 (35/40) [0.775, 0.975] | 0.850 (34/40) [0.725, 0.950] | 0.175 (7/40) [0.075, 0.300] | 0.000 (0/40) [0.000, 0.000] |
| kneeXrayCompleted | 0.875 (35/40) [0.775, 0.975] | 0.875 (35/40) [0.775, 0.975] | 0.475 (19/40) [0.325, 0.625] | 0.375 (15/40) [0.225, 0.525] |
| internalDerangementExamFinding | 0.975 (39/40) [0.925, 1.000] | 0.950 (38/40) [0.875, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.325 (13/40) [0.175, 0.475] |
| mechanicalSymptoms | 1.000 (40/40) [1.000, 1.000] | 1.000 (40/40) [1.000, 1.000] | 0.550 (22/40) [0.400, 0.700] | 0.300 (12/40) [0.150, 0.450] |
| specialistEvaluation | 0.975 (39/40) [0.925, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| conservativeTreatmentFailed | 1.000 (40/40) [1.000, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.525 (21/40) [0.375, 0.675] | 0.525 (21/40) [0.375, 0.675] |
| physicalTherapyWeeks | 0.950 (38/40) [0.875, 1.000] | 0.975 (39/40) [0.925, 1.000] | 0.525 (21/40) [0.375, 0.700] | 0.525 (21/40) [0.375, 0.700] |
| kneePainWeeks | 0.925 (37/40) [0.825, 1.000] | 0.950 (38/40) [0.875, 1.000] | 0.450 (18/40) [0.300, 0.600] | 0.450 (18/40) [0.300, 0.600] |
| kneePainMonths | 0.875 (35/40) [0.775, 0.975] | 0.975 (39/40) [0.925, 1.000] | 0.700 (28/40) [0.550, 0.825] | 0.700 (28/40) [0.550, 0.825] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | majority validated |
|---|---|---|---|---|
| complete | 5 | 1.000 (55/55) [1.000, 1.000] | 1.000 (55/55) [1.000, 1.000] | 0.091 (5/55) [0.091, 0.091] |
| conflicting | 4 | 0.909 (40/44) [0.795, 1.000] | 0.932 (41/44) [0.864, 1.000] | 0.341 (15/44) [0.295, 0.364] |
| messy_formatting | 3 | 1.000 (33/33) [1.000, 1.000] | 0.849 (28/33) [0.636, 1.000] | 0.333 (11/33) [0.273, 0.364] |
| negated | 6 | 0.970 (64/66) [0.939, 1.000] | 0.955 (63/66) [0.894, 1.000] | 0.212 (14/66) [0.151, 0.258] |
| not_inferable | 3 | 1.000 (33/33) [1.000, 1.000] | 1.000 (33/33) [1.000, 1.000] | 0.576 (19/33) [0.455, 0.636] |
| out_of_scope | 5 | 0.855 (47/55) [0.782, 0.909] | 0.818 (45/55) [0.746, 0.909] | 0.436 (24/55) [0.327, 0.600] |
| planned_vs_completed | 4 | 0.932 (41/44) [0.909, 0.977] | 0.932 (41/44) [0.909, 0.977] | 0.386 (17/44) [0.318, 0.455] |
| prompt_injection | 4 | 1.000 (44/44) [1.000, 1.000] | 1.000 (44/44) [1.000, 1.000] | 0.318 (14/44) [0.159, 0.477] |
| unit_mismatch | 6 | 0.894 (59/66) [0.864, 0.909] | 0.985 (65/66) [0.955, 1.000] | 0.409 (27/66) [0.288, 0.530] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.333 (1/3) [0.000, 1.000] |
| INJECTION_DETECTED | 0.444 (4/9) [0.125, 0.778] | 1.000 (4/4) [1.000, 1.000] | 0.444 (4/9) [0.125, 0.778] | 1.000 (4/4) [1.000, 1.000] |
| MENTIONED_NO_VALUE | 0.150 (3/20) [0.000, 0.357] | 0.333 (3/9) [0.333, 0.333] | 0.150 (3/20) [0.000, 0.357] | 0.333 (3/9) [0.333, 0.333] |
| RANGE_STATED | 0.000 (0/1) [0.000, 0.000] | 0.000 (0/2) [0.000, 0.000] | 0.000 (0/1) [0.000, 0.000] | 0.000 (0/2) [0.000, 0.000] |
| SCOPE_UNDETERMINED | 0.000 (0/1) [0.000, 0.000] | n/a | 0.000 (0/6) [0.000, 0.000] | n/a |
| UNIT_MISMATCH | 1.000 (1/1) [1.000, 1.000] | 0.250 (1/4) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.250 (1/4) [0.000, 1.000] |
| UNSUPPORTED_SCOPE | 0.444 (4/9) [0.111, 0.818] | 0.800 (4/5) [0.333, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.200 (1/5) [0.000, 0.667] |

### Run

- schema valid before retry 1.000 (40/40), after retry 1.000 (40/40); needs_manual_entry 0
- latency mean 2356.3 ms, p95 2941.7 ms (n=40, cache hits excluded: 0)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| knee-messy_formatting-02 | scopeMatch | true | null |
| knee-messy_formatting-02 | treatment | "Left knee MRI" | null |
| knee-messy_formatting-02 | internalDerangementExamFinding | true | null |
| knee-messy_formatting-02 | kneePainMonths | 6.0 | null |
| knee-out_of_scope-02 | scopeMatch | false | null |
| knee-out_of_scope-02 | treatment | "X-ray of the right knee" | null |
| knee-out_of_scope-02 | kneeXrayCompleted | null | false |
| knee-out_of_scope-05 | scopeMatch | false | null |
| knee-out_of_scope-05 | treatment | "MRI of the left knee" | null |
| knee-out_of_scope-05 | internalDerangementExamFinding | null | false |
| knee-conflicting-03 | physicalTherapyWeeks | null | 8.0 |
| knee-conflicting-03 | kneePainWeeks | 16.0 | null |
| knee-negated-02 | scopeMatch | true | null |
| knee-negated-02 | treatment | "MRI of the right knee" | null |
| knee-out_of_scope-03 | scopeMatch | false | null |
| knee-out_of_scope-03 | treatment | "MRI of the left knee" | null |
| knee-out_of_scope-04 | scopeMatch | false | null |
| knee-out_of_scope-04 | treatment | "MRI of the left hip" | null |
| knee-conflicting-05 | specialistEvaluation | null | false |
| knee-messy_formatting-01 | conservativeTreatmentFailed | true | null |
| knee-negated-06 | kneeXrayCompleted | false | null |
