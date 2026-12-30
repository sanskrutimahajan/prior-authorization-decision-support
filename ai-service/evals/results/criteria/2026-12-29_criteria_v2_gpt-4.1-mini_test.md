# Criteria extraction, test: criteria_v2 x gpt-4.1-mini

Run on 2026-12-29 (commit 2e2332bf34bf11f2bf0666adad74fee122d26078). Test split, run once; all four policies below, targets on the synthetic ones. Cost: $0.005302 (4 model calls, 0 cached).

| metric | value |
|---|---|
| precision | 1.0 (14/14) |
| recall | 0.933 (14/15) |
| threshold accuracy | 1.0 (6/6) |
| citation accuracy | 1.0 (14/14) |
| OR-group agreement | 1.0 (14/14) |
| qualifier captured (reported, not gated) | 0.75 (3/4) |

Synthetic test policies only (demo-payer-c_knee-mri_v1, demo-payer-d_lesi_v1, demo-payer-d_lesi_v2): precision 1.0, recall 1.0, threshold 1.0, citation 1.0.

- Target precision >= 0.9: 1.0, met.
- Target recall >= 0.9: 1.0, met.
- Target threshold_accuracy >= 0.9: 1.0, met.
- Target citation_accuracy >= 0.9: 1.0, met.

## demo-payer-c_knee-mri_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| kneeXrayCompleted | yes | yes | ok | ok | ok |  |
| kneePainDuration | yes | yes (4 weeks) | ok | ok | ok |  |
| physicalTherapyWeeks | yes | yes (6 weeks) | ok | ok | ok |  |
| specialistEvaluation | yes | yes | ok | ok | ok | **wrong** |

## demo-payer-d_lesi_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| physicalTherapyWeeks | yes | yes (4 weeks) | ok | ok | ok |  |
| symptomsDurationMonths | yes | yes (2 months) | ok | ok | ok |  |
| functionalLimitation | yes | yes | ok | ok | ok |  |

## demo-payer-d_lesi_v2

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| physicalTherapyWeeks | yes | yes (6 weeks) | ok | ok | ok |  |
| symptomsDurationMonths | yes | yes (2 months) | ok | ok | ok |  |
| functionalLimitation | yes | yes | ok | ok | ok |  |
| imagingAvailable | yes | yes | ok | ok | ok |  |

## cms-L39240

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| imagingAvailable | yes | yes | ok | ok | ok | ok |
| functionalLimitation | yes | yes | ok | ok | ok | ok |
| symptomsDurationMonths | yes | **no** |  |  |  |  |
| conservativeTreatmentFailed | yes | yes | ok | ok | ok | ok |

Dropped: threshold_not_in_quote (symptomsDurationMonths)

Not mapped: Active rehabilitation or exercise program participation
