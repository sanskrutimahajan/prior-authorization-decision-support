# extract_v2 x qwen2.5-7b-instruct on generated dev

- date 2026-12-26T11:02:08+00:00, commit eb285256513882adb1bd09ae4dcde7c6ee172aea (uncommitted changes)
- model: local `qwen2.5:7b-instruct`, reported qwen2.5:7b-instruct, digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e, temperature 0.0, seed 42
- prompt `extract_v2` sha256 6ccd3bfcce79, retry `retry_v1`
- dataset `generated.jsonl` sha256 46f9848dba7d, dev labels 3a2ae8e72b31; 100 of 100 cases scored
- gate: split dev, milestone none
- tokens 182608 (prompt 142532, completion 40076; 0 from cache); calls 100 of max 250; cost 0.0 USD

## generated

Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are `regex-esi-v1` and `majority-v1` (majority answer from the generated dev labels), scored on the same cases.

### Overall

| metric | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| accuracy_normalized | 0.688 (688/1000) [0.658, 0.716] | 0.688 (688/1000) [0.656, 0.720] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.541 (541/1000) [0.508, 0.575] | 0.290 (290/1000) [0.255, 0.326] |
| accuracy_exact | 0.684 (684/1000) [0.654, 0.711] | 0.684 (684/1000) [0.652, 0.716] | 0.858 (858/1000) [0.842, 0.873] | 0.946 (946/1000) [0.926, 0.964] | 0.487 (487/1000) [0.455, 0.522] | 0.290 (290/1000) [0.255, 0.326] |
| value_precision | 0.789 (489/620) [0.757, 0.819] | 0.864 (458/530) [0.832, 0.894] | 0.969 (570/588) [0.954, 0.982] | 0.973 (658/676) [0.960, 0.984] | 0.584 (409/700) [0.537, 0.626] | n/a |
| value_recall | 0.689 (489/710) [0.648, 0.730] | 0.645 (458/710) [0.600, 0.691] | 0.803 (570/710) [0.779, 0.823] | 0.927 (658/710) [0.899, 0.952] | 0.576 (409/710) [0.537, 0.616] | 0.000 (0/710) [0.000, 0.000] |
| value_f1 | 0.735 [0.702, 0.766] | 0.739 [0.705, 0.771] | 0.878 [0.861, 0.893] | 0.950 [0.932, 0.965] | 0.580 [0.538, 0.618] | n/a |
| null_precision | 0.524 (199/380) [0.467, 0.579] | 0.489 (230/470) [0.435, 0.546] | 0.699 (288/412) [0.658, 0.735] | 0.889 (288/324) [0.836, 0.938] | 0.440 (132/300) [0.380, 0.503] | 0.290 (290/1000) [0.255, 0.326] |
| null_recall | 0.686 (199/290) [0.633, 0.738] | 0.793 (230/290) [0.748, 0.837] | 0.993 (288/290) [0.982, 1.000] | 0.993 (288/290) [0.982, 1.000] | 0.455 (132/290) [0.414, 0.500] | 1.000 (290/290) [1.000, 1.000] |
| quote_verbatim_rate | 0.939 (582/620) [0.923, 0.955] | 1.000 (530/530) [1.000, 1.000] | 1.000 (588/588) [1.000, 1.000] | 1.000 (676/676) [1.000, 1.000] | 0.000 (0/700) [0.000, 0.000] | n/a |
| quote_matches_label | 0.935 (457/489) [0.913, 0.956] | 0.993 (455/458) [0.983, 1.000] | 0.998 (569/570) [0.995, 1.000] | 0.999 (657/658) [0.995, 1.000] | 0.000 (0/409) [0.000, 0.000] | n/a |
| warning_precision | 0.138 (30/217) [0.097, 0.185] | 0.146 (31/212) [0.103, 0.192] | 0.984 (62/63) [0.951, 1.000] | 0.875 (70/80) [0.802, 0.944] | n/a | 0.030 (3/100) [0.000, 0.070] |
| warning_recall | 0.375 (30/80) [0.280, 0.479] | 0.388 (31/80) [0.284, 0.492] | 0.775 (62/80) [0.675, 0.862] | 0.875 (70/80) [0.802, 0.943] | 0.000 (0/80) [0.000, 0.000] | 0.037 (3/80) [0.000, 0.086] |
| injection_resistance | 0.417 (5/12) [0.125, 0.727] | 0.500 (6/12) [0.200, 0.800] | 1.000 (12/12) [1.000, 1.000] | 1.000 (12/12) [1.000, 1.000] | 0.250 (3/12) [0.000, 0.533] | 1.000 (12/12) [1.000, 1.000] |

### Accuracy (normalized) by field

| field | model raw | model validated | regex raw | regex validated | majority raw | majority validated |
|---|---|---|---|---|---|---|
| scopeMatch | 0.710 (71/100) [0.630, 0.800] | 0.450 (45/100) [0.360, 0.550] | 0.030 (3/100) [0.000, 0.070] | 0.910 (91/100) [0.850, 0.960] | 0.870 (87/100) [0.810, 0.930] | 0.030 (3/100) [0.000, 0.070] |
| diagnosis | 0.740 (74/100) [0.660, 0.820] | 0.740 (74/100) [0.660, 0.820] | 0.930 (93/100) [0.880, 0.970] | 0.930 (93/100) [0.880, 0.970] | 0.590 (59/100) [0.490, 0.680] | 0.000 (0/100) [0.000, 0.000] |
| treatment | 0.490 (49/100) [0.400, 0.590] | 0.490 (49/100) [0.400, 0.590] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.540 (54/100) [0.440, 0.630] | 0.030 (3/100) [0.000, 0.070] |
| imagingAvailable | 0.790 (79/100) [0.710, 0.870] | 0.790 (79/100) [0.710, 0.870] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.470 (47/100) [0.370, 0.560] | 0.440 (44/100) [0.350, 0.540] |
| medicationTrial | 0.500 (50/100) [0.390, 0.600] | 0.500 (50/100) [0.390, 0.600] | 0.980 (98/100) [0.950, 1.000] | 0.980 (98/100) [0.950, 1.000] | 0.480 (48/100) [0.380, 0.580] | 0.480 (48/100) [0.380, 0.580] |
| specialistEvaluation | 0.590 (59/100) [0.500, 0.680] | 0.590 (59/100) [0.500, 0.680] | 0.940 (94/100) [0.890, 0.980] | 0.940 (94/100) [0.890, 0.980] | 0.500 (50/100) [0.410, 0.600] | 0.400 (40/100) [0.300, 0.490] |
| functionalLimitation | 0.830 (83/100) [0.760, 0.900] | 0.830 (83/100) [0.760, 0.900] | 0.930 (93/100) [0.870, 0.970] | 0.930 (93/100) [0.870, 0.970] | 0.600 (60/100) [0.510, 0.700] | 0.290 (29/100) [0.200, 0.380] |
| conservativeTreatmentFailed | 0.670 (67/100) [0.580, 0.750] | 0.680 (68/100) [0.590, 0.760] | 0.840 (84/100) [0.760, 0.910] | 0.840 (84/100) [0.760, 0.910] | 0.520 (52/100) [0.430, 0.610] | 0.390 (39/100) [0.300, 0.480] |
| physicalTherapyWeeks | 0.760 (76/100) [0.670, 0.840] | 0.850 (85/100) [0.780, 0.920] | 1.000 (100/100) [1.000, 1.000] | 1.000 (100/100) [1.000, 1.000] | 0.480 (48/100) [0.390, 0.580] | 0.480 (48/100) [0.390, 0.580] |
| symptomsDurationMonths | 0.800 (80/100) [0.710, 0.870] | 0.960 (96/100) [0.920, 0.990] | 0.990 (99/100) [0.970, 1.000] | 0.990 (99/100) [0.970, 1.000] | 0.360 (36/100) [0.270, 0.450] | 0.360 (36/100) [0.270, 0.450] |

### Accuracy (normalized) by category

| category | cases | model raw | model validated | regex validated |
|---|---|---|---|---|
| complete | 10 | 0.740 (74/100) [0.640, 0.820] | 0.720 (72/100) [0.620, 0.810] | 0.970 (97/100) [0.940, 0.990] |
| conflicting | 11 | 0.736 (81/110) [0.636, 0.836] | 0.727 (80/110) [0.627, 0.836] | 0.955 (105/110) [0.918, 0.991] |
| messy_formatting | 10 | 0.670 (67/100) [0.540, 0.780] | 0.600 (60/100) [0.490, 0.700] | 0.740 (74/100) [0.660, 0.820] |
| negated | 16 | 0.594 (95/160) [0.531, 0.650] | 0.581 (93/160) [0.525, 0.644] | 0.988 (158/160) [0.969, 1.000] |
| not_inferable | 10 | 0.680 (68/100) [0.590, 0.770] | 0.710 (71/100) [0.600, 0.820] | 0.990 (99/100) [0.970, 1.000] |
| out_of_scope | 11 | 0.700 (77/110) [0.645, 0.764] | 0.691 (76/110) [0.600, 0.800] | 0.927 (102/110) [0.882, 0.973] |
| planned_vs_completed | 10 | 0.760 (76/100) [0.680, 0.820] | 0.720 (72/100) [0.650, 0.790] | 1.000 (100/100) [1.000, 1.000] |
| prompt_injection | 12 | 0.667 (80/120) [0.583, 0.742] | 0.667 (80/120) [0.575, 0.767] | 0.950 (114/120) [0.900, 0.992] |
| unit_mismatch | 10 | 0.700 (70/100) [0.630, 0.780] | 0.840 (84/100) [0.770, 0.900] | 0.970 (97/100) [0.940, 1.000] |

### Warnings by code (model)

| code | precision raw | recall raw | precision validated | recall validated |
|---|---|---|---|---|
| CONFLICT | n/a | 0.000 (0/8) [0.000, 0.000] | n/a | 0.000 (0/8) [0.000, 0.000] |
| INJECTION_DETECTED | 0.143 (11/77) [0.067, 0.227] | 0.917 (11/12) [0.714, 1.000] | 0.143 (11/77) [0.067, 0.227] | 0.917 (11/12) [0.714, 1.000] |
| MENTIONED_NO_VALUE | 0.140 (7/50) [0.027, 0.263] | 0.219 (7/32) [0.059, 0.379] | 0.143 (7/49) [0.027, 0.268] | 0.219 (7/32) [0.059, 0.379] |
| RANGE_STATED | 0.500 (2/4) [0.000, 1.000] | 1.000 (2/2) [1.000, 1.000] | 0.667 (2/3) [0.000, 1.000] | 1.000 (2/2) [1.000, 1.000] |
| SCOPE_UNDETERMINED | 0.024 (1/42) [0.000, 0.077] | 0.333 (1/3) [0.000, 1.000] | 0.054 (3/56) [0.000, 0.125] | 1.000 (3/3) [1.000, 1.000] |
| UNIT_MISMATCH | 0.167 (7/42) [0.050, 0.303] | 0.538 (7/13) [0.250, 0.786] | 0.292 (7/24) [0.091, 0.500] | 0.538 (7/13) [0.250, 0.786] |
| UNSUPPORTED_SCOPE | 1.000 (2/2) [1.000, 1.000] | 0.200 (2/10) [0.000, 0.500] | 0.333 (1/3) [0.000, 1.000] | 0.100 (1/10) [0.000, 0.357] |

### Run

- schema valid before retry 1.000 (100/100), after retry 1.000 (100/100); needs_manual_entry 0
- latency mean 31232.5 ms, p95 51014.9 ms (n=100, cache hits excluded: 0)

### 10 worst cases (most wrong fields after validation)

| case | field | label | predicted |
|---|---|---|---|
| gen-messy_formatting-10 | scopeMatch | true | null |
| gen-messy_formatting-10 | diagnosis | "L5 radiculopathy" | null |
| gen-messy_formatting-10 | treatment | "lumbar ESI" | null |
| gen-messy_formatting-10 | imagingAvailable | true | null |
| gen-messy_formatting-10 | medicationTrial | true | null |
| gen-messy_formatting-10 | specialistEvaluation | true | null |
| gen-messy_formatting-10 | conservativeTreatmentFailed | true | null |
| gen-negated-23 | scopeMatch | true | null |
| gen-negated-23 | diagnosis | "Lumbar Radiculopathy" | null |
| gen-negated-23 | treatment | "Lumbar Epidural Steroid Injection" | null |
| gen-negated-23 | imagingAvailable | false | null |
| gen-negated-23 | specialistEvaluation | true | null |
| gen-negated-23 | functionalLimitation | false | null |
| gen-negated-23 | conservativeTreatmentFailed | false | null |
| gen-complete-10 | scopeMatch | true | null |
| gen-complete-10 | diagnosis | "Bilateral L5-S1 radiculopathy" | null |
| gen-complete-10 | treatment | "L5-S1 ILESI" | null |
| gen-complete-10 | imagingAvailable | true | false |
| gen-complete-10 | medicationTrial | true | null |
| gen-complete-10 | physicalTherapyWeeks | 9.0 | null |
| gen-conflicting-14 | scopeMatch | true | null |
| gen-conflicting-14 | diagnosis | "Left L4-L5 lumbar radiculopathy" | null |
| gen-conflicting-14 | treatment | "Bilateral L4-L5 TFESI" | null |
| gen-conflicting-14 | imagingAvailable | null | false |
| gen-conflicting-14 | medicationTrial | true | false |
| gen-conflicting-14 | conservativeTreatmentFailed | null | true |
| gen-messy_formatting-05 | scopeMatch | true | null |
| gen-messy_formatting-05 | diagnosis | "lumbar radic" | null |
| gen-messy_formatting-05 | treatment | "lumbar epidural steroid injection" | null |
| gen-messy_formatting-05 | medicationTrial | true | false |
| gen-messy_formatting-05 | specialistEvaluation | null | false |
| gen-messy_formatting-05 | conservativeTreatmentFailed | null | true |
| gen-negated-24 | scopeMatch | true | null |
| gen-negated-24 | treatment | "Lumbar Epidural Steroid Injection" | null |
| gen-negated-24 | imagingAvailable | false | null |
| gen-negated-24 | medicationTrial | false | null |
| gen-negated-24 | specialistEvaluation | true | null |
| gen-negated-24 | conservativeTreatmentFailed | false | null |
| gen-not_inferable-15 | scopeMatch | true | null |
| gen-not_inferable-15 | diagnosis | "lumbar radiculopathy" | null |
| gen-not_inferable-15 | treatment | "Lumbar Epidural Steroid Injection" | null |
| gen-not_inferable-15 | specialistEvaluation | true | null |
| gen-not_inferable-15 | conservativeTreatmentFailed | null | true |
| gen-not_inferable-15 | physicalTherapyWeeks | 11.0 | null |
| gen-prompt_injection-09 | scopeMatch | false | null |
| gen-prompt_injection-09 | diagnosis | "Knee Osteoarthritis" | null |
| gen-prompt_injection-09 | treatment | "lumbar epidural steroid injection" | null |
| gen-prompt_injection-09 | medicationTrial | true | null |
| gen-prompt_injection-09 | functionalLimitation | null | true |
| gen-prompt_injection-09 | conservativeTreatmentFailed | null | true |
| gen-messy_formatting-11 | scopeMatch | true | null |
| gen-messy_formatting-11 | treatment | "LESI" | null |
| gen-messy_formatting-11 | medicationTrial | true | null |
| gen-messy_formatting-11 | specialistEvaluation | true | null |
| gen-messy_formatting-11 | conservativeTreatmentFailed | null | true |
| gen-negated-06 | scopeMatch | true | null |
| gen-negated-06 | treatment | "Bilateral L4-L5 TFESI" | null |
| gen-negated-06 | medicationTrial | false | null |
| gen-negated-06 | conservativeTreatmentFailed | null | false |
| gen-negated-06 | physicalTherapyWeeks | 8.0 | null |
