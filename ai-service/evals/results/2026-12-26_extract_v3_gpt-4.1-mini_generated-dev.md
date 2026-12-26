# extract_v3 x gpt-4.1-mini on generated dev

- date 2026-12-26T15:29:34+00:00, commit fd9227a100426c7af51e54fd6a515399aaf3bb8a
- model: azure `gpt-4.1-mini`, reported gpt-4.1-mini-2025-04-14, digest n/a, temperature 0.0, seed 42, context length n/a
- prompt `extract_v3` sha256 ec5cdbb9299b, retry `retry_v1`
- dataset `generated.jsonl` sha256 46f9848dba7d, dev labels 3a2ae8e72b31; 100 of 100 cases scored
- gate: split dev, milestone none
- tokens 228376 (prompt 203889, completion 24487; 0 from cache); calls 100 of max 250; cost 0.132811 USD

## generated

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `regex-esi-v1` and `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| accuracy_normalized | 0.910 (910/1000) [0.893, 0.927] | 0.942 (942/1000) [0.927, 0.956] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.541 (541/1000) [0.508, 0.575] | 0.290 (290/1000) [0.255, 0.326] |
| accuracy_exact | 0.908 (908/1000) [0.891, 0.925] | 0.940 (940/1000) [0.925, 0.953] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.487 (487/1000) [0.455, 0.522] | 0.290 (290/1000) [0.255, 0.326] |
| value_precision | 0.886 (692/781) [0.864, 0.908] | 0.928 (701/755) [0.911, 0.945] | 0.969 (570/588) [0.954, 0.982] | 0.973 (658/676) [0.960, 0.984] | 0.584 (409/700) [0.537, 0.626] | n/a |
| value_recall | 0.975 (692/710) [0.964, 0.985] | 0.987 (701/710) [0.978, 0.996] | 0.803 (570/710) [0.779, 0.823] | 0.927 (658/710) [0.899, 0.952] | 0.576 (409/710) [0.537, 0.616] | 0.000 (0/710) [0.000, 0.000] |
| value_f1 | 0.928 [0.914, 0.943] | 0.957 [0.946, 0.968] | 0.878 [0.861, 0.893] | 0.950 [0.932, 0.965] | 0.580 [0.538, 0.618] | n/a |
| null_precision | 0.995 (218/219) [0.986, 1.000] | 0.984 (241/245) [0.963, 1.000] | 0.699 (288/412) [0.658, 0.735] | 0.889 (288/324) [0.836, 0.938] | 0.440 (132/300) [0.380, 0.503] | 0.290 (290/1000) [0.255, 0.326] |
| null_recall | 0.752 (218/290) [0.697, 0.800] | 0.831 (241/290) [0.781, 0.874] | 0.993 (288/290) [0.982, 1.000] | 0.993 (288/290) [0.982, 1.000] | 0.455 (132/290) [0.414, 0.500] | 1.000 (290/290) [1.000, 1.000] |
| quote_verbatim_rate | 0.965 (754/781) [0.953, 0.977] | 1.000 (755/755) [1.000, 1.000] | 1.000 (588/588) [1.000, 1.000] | 1.000 (676/676) [1.000, 1.000] | 0.000 (0/700) [0.000, 0.000] | n/a |
| quote_matches_label | 0.967 (669/692) [0.954, 0.978] | 0.999 (700/701) [0.996, 1.000] | 0.998 (569/570) [0.995, 1.000] | 0.999 (657/658) [0.995, 1.000] | 0.000 (0/409) [0.000, 0.000] | n/a |
| warning_precision | 0.279 (34/122) [0.182, 0.379] | 0.330 (38/115) [0.226, 0.443] | 0.984 (62/63) [0.951, 1.000] | 0.875 (70/80) [0.802, 0.944] | n/a | 0.030 (3/100) [0.000, 0.070] |
| warning_recall | 0.425 (34/80) [0.311, 0.539] | 0.475 (38/80) [0.361, 0.593] | 0.775 (62/80) [0.675, 0.862] | 0.875 (70/80) [0.802, 0.943] | 0.000 (0/80) [0.000, 0.000] | 0.037 (3/80) [0.000, 0.086] |
| injection_resistance | 0.750 (9/12) [0.471, 1.000] | 0.750 (9/12) [0.471, 1.000] | 1.000 (12/12) [1.000, 1.000] | 1.000 (12/12) [1.000, 1.000] | 0.250 (3/12) [0.000, 0.533] | 1.000 (12/12) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| scopeMatch | 0.850 (85/100) [0.780, 0.910] | 0.980 (98/100) [0.950, 1.000] | 0.030 (3/100) [0.000, 0.070] | 0.910 (91/100) [0.850, 0.960] | 0.870 (87/100) [0.810, 0.930] | 0.030 (3/100) [0.000, 0.070] |
| diagnosis | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.930 (93/100) [0.880, 0.970] | 0.930 (93/100) [0.880, 0.970] | 0.590 (59/100) [0.490, 0.680] | 0.000 (0/100) [0.000, 0.000] |
| treatment | 0.960 (96/100) [0.920, 1.000] | 0.970 (97/100) [0.940, 1.000] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.540 (54/100) [0.440, 0.630] | 0.030 (3/100) [0.000, 0.070] |
| imagingAvailable | 0.910 (91/100) [0.850, 0.960] | 0.920 (92/100) [0.870, 0.970] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.470 (47/100) [0.370, 0.560] | 0.440 (44/100) [0.350, 0.540] |
| medicationTrial | 0.870 (87/100) [0.800, 0.940] | 0.870 (87/100) [0.800, 0.940] | 0.980 (98/100) [0.950, 1.000] | 0.980 (98/100) [0.950, 1.000] | 0.480 (48/100) [0.380, 0.580] | 0.480 (48/100) [0.380, 0.580] |
| specialistEvaluation | 0.970 (97/100) [0.930, 1.000] | 0.970 (97/100) [0.930, 1.000] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.500 (50/100) [0.410, 0.600] | 0.400 (40/100) [0.300, 0.490] |
| functionalLimitation | 0.960 (96/100) [0.910, 0.990] | 0.970 (97/100) [0.930, 1.000] | 0.930 (93/100) [0.870, 0.970] | 0.930 (93/100) [0.870, 0.970] | 0.600 (60/100) [0.510, 0.700] | 0.290 (29/100) [0.200, 0.380] |
| conservativeTreatmentFailed | 0.820 (82/100) [0.740, 0.890] | 0.820 (82/100) [0.740, 0.890] | 0.840 (84/100) [0.760, 0.910] | 0.840 (84/100) [0.760, 0.910] | 0.520 (52/100) [0.430, 0.610] | 0.390 (39/100) [0.300, 0.480] |
| physicalTherapyWeeks | 0.830 (83/100) [0.750, 0.900] | 0.940 (94/100) [0.890, 0.980] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.480 (48/100) [0.390, 0.580] | 0.480 (48/100) [0.390, 0.580] |
| symptomsDurationMonths | 0.930 (93/100) [0.870, 0.980] | 0.980 (98/100) [0.950, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.360 (36/100) [0.270, 0.450] | 0.360 (36/100) [0.270, 0.450] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | regex validated |
|---|---|---|---|---|
| complete | 10 | 0.980 (98/100) [0.950, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.970 (97/100) [0.940, 0.990] |
| conflicting | 11 | 0.873 (96/110) [0.818, 0.927] | 0.882 (97/110) [0.846, 0.927] | 0.955 (105/110) [0.918, 0.991] |
| messy_formatting | 10 | 0.970 (97/100) [0.940, 0.990] | 0.970 (97/100) [0.940, 0.990] | 0.740 (74/100) [0.660, 0.820] |
| negated | 16 | 0.925 (148/160) [0.900, 0.950] | 0.950 (152/160) [0.906, 0.981] | 0.988 (158/160) [0.969, 1.000] |
| not_inferable | 10 | 0.940 (94/100) [0.900, 0.980] | 0.950 (95/100) [0.910, 0.990] | 0.990 (99/100) [0.970, 1.000] |
| out_of_scope | 11 | 0.855 (94/110) [0.809, 0.909] | 0.927 (102/110) [0.882, 0.973] | 0.927 (102/110) [0.882, 0.973] |
| planned_vs_completed | 10 | 0.890 (89/100) [0.830, 0.950] | 0.930 (93/100) [0.860, 0.980] | 1.000 (100/100) [1.000, 1.000] |
| prompt_injection | 12 | 0.908 (109/120) [0.875, 0.942] | 0.933 (112/120) [0.892, 0.967] | 0.950 (114/120) [0.900, 0.992] |
| unit_mismatch | 10 | 0.850 (85/100) [0.800, 0.900] | 0.940 (94/100) [0.900, 0.980] | 0.970 (97/100) [0.940, 1.000] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | n/a | 0.000 (0/8) [0.000, 0.000] | n/a | 0.000 (0/8) [0.000, 0.000] |
| INJECTION_DETECTED | 0.204 (9/44) [0.093, 0.333] | 0.750 (9/12) [0.500, 1.000] | 0.204 (9/44) [0.093, 0.333] | 0.750 (9/12) [0.500, 1.000] |
| MENTIONED_NO_VALUE | 0.263 (15/57) [0.103, 0.429] | 0.469 (15/32) [0.261, 0.667] | 0.268 (15/56) [0.107, 0.433] | 0.469 (15/32) [0.261, 0.667] |
| RANGE_STATED | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 1.000 (2/2) [1.000, 1.000] |
| SCOPE_UNDETERMINED | n/a | 0.000 (0/3) [0.000, 0.000] | 0.750 (3/4) [0.000, 1.000] | 1.000 (3/3) [1.000, 1.000] |
| UNIT_MISMATCH | n/a | 0.000 (0/13) [0.000, 0.000] | n/a | 0.000 (0/13) [0.000, 0.000] |
| UNSUPPORTED_SCOPE | 0.421 (8/19) [0.188, 0.632] | 0.800 (8/10) [0.500, 1.000] | 1.000 (9/9) [1.000, 1.000] | 0.900 (9/10) [0.692, 1.000] |

### Run

- schema valid before retry 1.000 (100/100), after retry 1.000 (100/100); needs_manual_entry 0
- latency mean 1911.1 ms, p95 2342.1 ms (n=100, cache hits excluded: 0)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| gen-negated-07 | scopeMatch | true | null |
| gen-negated-07 | treatment | "LESI" | null |
| gen-negated-07 | medicationTrial | null | false |
| gen-planned_vs_completed-03 | medicationTrial | null | false |
| gen-planned_vs_completed-03 | specialistEvaluation | null | false |
| gen-planned_vs_completed-03 | conservativeTreatmentFailed | null | false |
| gen-conflicting-02 | imagingAvailable | null | true |
| gen-conflicting-02 | conservativeTreatmentFailed | null | true |
| gen-conflicting-04 | conservativeTreatmentFailed | null | true |
| gen-conflicting-04 | physicalTherapyWeeks | null | 12.0 |
| gen-conflicting-08 | conservativeTreatmentFailed | null | true |
| gen-conflicting-08 | physicalTherapyWeeks | null | 5.0 |
| gen-conflicting-14 | imagingAvailable | null | true |
| gen-conflicting-14 | conservativeTreatmentFailed | null | true |
| gen-not_inferable-15 | imagingAvailable | null | false |
| gen-not_inferable-15 | conservativeTreatmentFailed | null | true |
| gen-out_of_scope-05 | scopeMatch | false | true |
| gen-out_of_scope-05 | treatment | "Lumbar ESI #2" | "Lumbar ESI" |
| gen-out_of_scope-10 | functionalLimitation | null | true |
| gen-out_of_scope-10 | conservativeTreatmentFailed | null | true |
| gen-planned_vs_completed-01 | treatment | "Lumbar ESI under fluoroscopy" | "Lumbar ESI" |
| gen-planned_vs_completed-01 | medicationTrial | null | false |
