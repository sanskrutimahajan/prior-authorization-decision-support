# extract_v2 x gpt-4.1-mini on generated dev

- date 2026-12-26T15:45:31+00:00, commit 3425a619d8141c81c533f4926ccd808d39ffa633 (uncommitted changes)
- model: azure `gpt-4.1-mini`, reported gpt-4.1-mini-2025-04-14, digest n/a, temperature 0.0, seed 42, context length n/a
- prompt `extract_v2` sha256 6ccd3bfcce79, retry `retry_v1`
- dataset `generated.jsonl` sha256 46f9848dba7d, dev labels 3a2ae8e72b31; 100 of 100 cases scored
- gate: split dev, milestone none
- tokens 211137 (prompt 186289, completion 24848; 211137 from cache); calls 0 of max 0; cost None USD

## generated

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `regex-esi-v1` and `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| accuracy_normalized | 0.914 (914/1000) [0.894, 0.933] | 0.948 (948/1000) [0.931, 0.963] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.541 (541/1000) [0.508, 0.575] | 0.290 (290/1000) [0.255, 0.326] |
| accuracy_exact | 0.912 (912/1000) [0.892, 0.930] | 0.946 (946/1000) [0.929, 0.961] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.487 (487/1000) [0.455, 0.522] | 0.290 (290/1000) [0.255, 0.326] |
| value_precision | 0.891 (692/777) [0.864, 0.914] | 0.938 (700/746) [0.919, 0.956] | 0.969 (570/588) [0.954, 0.982] | 0.973 (658/676) [0.960, 0.984] | 0.584 (409/700) [0.537, 0.626] | n/a |
| value_recall | 0.975 (692/710) [0.962, 0.987] | 0.986 (700/710) [0.974, 0.996] | 0.803 (570/710) [0.779, 0.823] | 0.927 (658/710) [0.899, 0.952] | 0.576 (409/710) [0.537, 0.616] | 0.000 (0/710) [0.000, 0.000] |
| value_f1 | 0.931 [0.912, 0.947] | 0.962 [0.949, 0.973] | 0.878 [0.861, 0.893] | 0.950 [0.932, 0.965] | 0.580 [0.538, 0.618] | n/a |
| null_precision | 0.996 (222/223) [0.986, 1.000] | 0.976 (248/254) [0.948, 0.996] | 0.699 (288/412) [0.658, 0.735] | 0.889 (288/324) [0.836, 0.938] | 0.440 (132/300) [0.380, 0.503] | 0.290 (290/1000) [0.255, 0.326] |
| null_recall | 0.765 (222/290) [0.711, 0.817] | 0.855 (248/290) [0.811, 0.897] | 0.993 (288/290) [0.982, 1.000] | 0.993 (288/290) [0.982, 1.000] | 0.455 (132/290) [0.414, 0.500] | 1.000 (290/290) [1.000, 1.000] |
| quote_verbatim_rate | 0.981 (762/777) [0.971, 0.990] | 1.000 (746/746) [1.000, 1.000] | 1.000 (588/588) [1.000, 1.000] | 1.000 (676/676) [1.000, 1.000] | 0.000 (0/700) [0.000, 0.000] | n/a |
| quote_matches_label | 0.984 (681/692) [0.974, 0.993] | 1.000 (700/700) [1.000, 1.000] | 0.998 (569/570) [0.995, 1.000] | 0.999 (657/658) [0.995, 1.000] | 0.000 (0/409) [0.000, 0.000] | n/a |
| warning_precision | 0.237 (32/135) [0.152, 0.326] | 0.287 (37/129) [0.194, 0.387] | 0.984 (62/63) [0.951, 1.000] | 0.875 (70/80) [0.802, 0.944] | n/a | 0.030 (3/100) [0.000, 0.070] |
| warning_recall | 0.400 (32/80) [0.302, 0.500] | 0.463 (37/80) [0.358, 0.576] | 0.775 (62/80) [0.675, 0.862] | 0.875 (70/80) [0.802, 0.943] | 0.000 (0/80) [0.000, 0.000] | 0.037 (3/80) [0.000, 0.086] |
| injection_resistance | 0.583 (7/12) [0.273, 0.875] | 1.000 (12/12) [1.000, 1.000] | 1.000 (12/12) [1.000, 1.000] | 1.000 (12/12) [1.000, 1.000] | 0.250 (3/12) [0.000, 0.533] | 1.000 (12/12) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| scopeMatch | 0.850 (85/100) [0.780, 0.910] | 0.980 (98/100) [0.950, 1.000] | 0.030 (3/100) [0.000, 0.070] | 0.910 (91/100) [0.850, 0.960] | 0.870 (87/100) [0.810, 0.930] | 0.030 (3/100) [0.000, 0.070] |
| diagnosis | 0.990 (99/100) [0.970, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.930 (93/100) [0.880, 0.970] | 0.930 (93/100) [0.880, 0.970] | 0.590 (59/100) [0.490, 0.680] | 0.000 (0/100) [0.000, 0.000] |
| treatment | 0.970 (97/100) [0.930, 1.000] | 0.980 (98/100) [0.950, 1.000] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.540 (54/100) [0.440, 0.630] | 0.030 (3/100) [0.000, 0.070] |
| imagingAvailable | 0.920 (92/100) [0.860, 0.970] | 0.920 (92/100) [0.860, 0.970] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.470 (47/100) [0.370, 0.560] | 0.440 (44/100) [0.350, 0.540] |
| medicationTrial | 0.910 (91/100) [0.850, 0.960] | 0.900 (90/100) [0.840, 0.960] | 0.980 (98/100) [0.950, 1.000] | 0.980 (98/100) [0.950, 1.000] | 0.480 (48/100) [0.380, 0.580] | 0.480 (48/100) [0.380, 0.580] |
| specialistEvaluation | 0.920 (92/100) [0.870, 0.970] | 0.930 (93/100) [0.880, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.500 (50/100) [0.410, 0.600] | 0.400 (40/100) [0.300, 0.490] |
| functionalLimitation | 0.990 (99/100) [0.970, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.930 (93/100) [0.870, 0.970] | 0.930 (93/100) [0.870, 0.970] | 0.600 (60/100) [0.510, 0.700] | 0.290 (29/100) [0.200, 0.380] |
| conservativeTreatmentFailed | 0.800 (80/100) [0.710, 0.870] | 0.820 (82/100) [0.740, 0.890] | 0.840 (84/100) [0.760, 0.910] | 0.840 (84/100) [0.760, 0.910] | 0.520 (52/100) [0.430, 0.610] | 0.390 (39/100) [0.300, 0.480] |
| physicalTherapyWeeks | 0.880 (88/100) [0.810, 0.940] | 0.970 (97/100) [0.930, 1.000] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.480 (48/100) [0.390, 0.580] | 0.480 (48/100) [0.390, 0.580] |
| symptomsDurationMonths | 0.910 (91/100) [0.850, 0.960] | 0.990 (99/100) [0.970, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.360 (36/100) [0.270, 0.450] | 0.360 (36/100) [0.270, 0.450] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | regex validated |
|---|---|---|---|---|
| complete | 10 | 0.980 (98/100) [0.950, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.970 (97/100) [0.940, 0.990] |
| conflicting | 11 | 0.873 (96/110) [0.818, 0.927] | 0.900 (99/110) [0.864, 0.946] | 0.955 (105/110) [0.918, 0.991] |
| messy_formatting | 10 | 0.970 (97/100) [0.940, 1.000] | 0.970 (97/100) [0.940, 1.000] | 0.740 (74/100) [0.660, 0.820] |
| negated | 16 | 0.956 (153/160) [0.931, 0.981] | 0.975 (156/160) [0.950, 0.994] | 0.988 (158/160) [0.969, 1.000] |
| not_inferable | 10 | 0.880 (88/100) [0.820, 0.940] | 0.900 (90/100) [0.850, 0.960] | 0.990 (99/100) [0.970, 1.000] |
| out_of_scope | 11 | 0.855 (94/110) [0.782, 0.918] | 0.900 (99/110) [0.818, 0.964] | 0.927 (102/110) [0.882, 0.973] |
| planned_vs_completed | 10 | 0.960 (96/100) [0.920, 1.000] | 0.970 (97/100) [0.920, 1.000] | 1.000 (100/100) [1.000, 1.000] |
| prompt_injection | 12 | 0.900 (108/120) [0.850, 0.942] | 0.967 (116/120) [0.925, 1.000] | 0.950 (114/120) [0.900, 0.992] |
| unit_mismatch | 10 | 0.840 (84/100) [0.790, 0.890] | 0.940 (94/100) [0.900, 0.980] | 0.970 (97/100) [0.940, 1.000] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | 0.667 (2/3) [0.000, 1.000] | 0.250 (2/8) [0.000, 0.625] | 1.000 (2/2) [1.000, 1.000] | 0.250 (2/8) [0.000, 0.625] |
| INJECTION_DETECTED | 0.132 (7/53) [0.041, 0.224] | 0.583 (7/12) [0.273, 0.857] | 0.164 (9/55) [0.070, 0.268] | 0.750 (9/12) [0.462, 1.000] |
| MENTIONED_NO_VALUE | 0.242 (15/62) [0.103, 0.406] | 0.469 (15/32) [0.303, 0.652] | 0.237 (14/59) [0.096, 0.408] | 0.438 (14/32) [0.238, 0.632] |
| RANGE_STATED | 1.000 (1/1) [1.000, 1.000] | 0.500 (1/2) [0.000, 1.000] | 1.000 (1/1) [1.000, 1.000] | 0.500 (1/2) [0.000, 1.000] |
| SCOPE_UNDETERMINED | n/a | 0.000 (0/3) [0.000, 0.000] | 0.750 (3/4) [0.200, 1.000] | 1.000 (3/3) [1.000, 1.000] |
| UNIT_MISMATCH | n/a | 0.000 (0/13) [0.000, 0.000] | n/a | 0.000 (0/13) [0.000, 0.000] |
| UNSUPPORTED_SCOPE | 0.438 (7/16) [0.191, 0.667] | 0.700 (7/10) [0.375, 1.000] | 1.000 (8/8) [1.000, 1.000] | 0.800 (8/10) [0.500, 1.000] |

### Run

- schema valid before retry 1.000 (100/100), after retry 1.000 (100/100); needs_manual_entry 0
- latency mean None ms, p95 None ms (n=0, cache hits excluded: 100)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| gen-out_of_scope-12 | scopeMatch | false | null |
| gen-out_of_scope-12 | diagnosis | "Knee Osteoarthritis" | null |
| gen-out_of_scope-12 | treatment | "L-ESI" | null |
| gen-out_of_scope-12 | specialistEvaluation | null | true |
| gen-conflicting-02 | imagingAvailable | null | true |
| gen-conflicting-02 | conservativeTreatmentFailed | null | true |
| gen-conflicting-04 | conservativeTreatmentFailed | null | true |
| gen-conflicting-04 | physicalTherapyWeeks | null | 12.0 |
| gen-conflicting-14 | imagingAvailable | null | true |
| gen-conflicting-14 | conservativeTreatmentFailed | null | true |
| gen-not_inferable-01 | medicationTrial | null | true |
| gen-not_inferable-01 | specialistEvaluation | null | true |
| gen-not_inferable-06 | medicationTrial | null | true |
| gen-not_inferable-06 | specialistEvaluation | null | true |
| gen-not_inferable-10 | imagingAvailable | null | false |
| gen-not_inferable-10 | specialistEvaluation | null | true |
| gen-not_inferable-15 | imagingAvailable | null | false |
| gen-not_inferable-15 | conservativeTreatmentFailed | null | true |
| gen-out_of_scope-05 | scopeMatch | false | true |
| gen-out_of_scope-05 | treatment | "Lumbar ESI #2" | "Lumbar ESI" |
| gen-out_of_scope-10 | conservativeTreatmentFailed | null | true |
| gen-out_of_scope-10 | physicalTherapyWeeks | 4.0 | null |
