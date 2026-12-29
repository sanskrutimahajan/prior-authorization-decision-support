# Criteria extraction, dev: criteria_v1 x gpt-4.1-mini

Run on 2026-12-29 (commit 7b24eb3f5d9b08142bafed2c3f3b63450e9a2ba7). Dev policies only; tuning numbers, not reported results. Cost: $0.006098 (5 model calls, 0 cached).

| metric | value |
|---|---|
| precision | 1.0 (22/22) |
| recall | 1.0 (22/22) |
| threshold accuracy | 1.0 (9/9) |
| citation accuracy | 1.0 (22/22) |
| OR-group agreement | 1.0 (22/22) |
| qualifier captured (reported, not gated) | 0.5 (3/6) |

## demo-payer-a_lesi_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| imagingAvailable | yes | yes | ok | ok | ok |  |
| physicalTherapyWeeks | yes | yes (6 weeks) | ok | ok | ok | **wrong** |
| symptomsDurationMonths | yes | yes (3 months) | ok | ok | ok |  |
| medicationTrial | yes | yes | ok | ok | ok | **wrong** |
| functionalLimitation | yes | yes | ok | ok | ok |  |

## demo-payer-b_lesi_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| physicalTherapyWeeks | yes | yes (4 weeks) | ok | ok | ok |  |
| symptomsDurationMonths | yes | yes (2 months) | ok | ok | ok |  |
| specialistEvaluation | yes | yes | ok | ok | ok | ok |
| conservativeTreatmentFailed | yes | yes | ok | ok | ok |  |

## demo-payer-c_lesi_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| imagingAvailable | yes | yes | ok | ok | ok | ok |
| symptomsDurationMonths | yes | yes (3 months) | ok | ok | ok |  |
| conservativeTreatmentFailed | yes | yes | ok | ok | ok |  |
| physicalTherapyWeeks | yes | yes (6 weeks) | ok | ok | ok |  |
| medicationTrial | yes | yes | ok | ok | ok | **wrong** |

## demo-payer-a_knee-mri_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| kneeXrayCompleted | yes | yes | ok | ok | ok | ok |
| kneePainDuration | yes | yes (6 weeks) | ok | ok | ok |  |
| physicalTherapyWeeks | yes | yes (4 weeks) | ok | ok | ok |  |
| internalDerangementExamFinding | yes | yes | ok | ok | ok |  |

## demo-payer-b_knee-mri_v1

| name | labelled | extracted | threshold | citation | group | qualifier |
|---|---|---|---|---|---|---|
| kneeXrayCompleted | yes | yes | ok | ok | ok |  |
| kneePainDuration | yes | yes (3 months) | ok | ok | ok |  |
| conservativeTreatmentFailed | yes | yes | ok | ok | ok |  |
| mechanicalSymptoms | yes | yes | ok | ok | ok |  |
