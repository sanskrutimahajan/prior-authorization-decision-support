# Spot-check sheet: cpap-ds-v3.1 (dev split only)

One dev case per profile. For each case, check that every field value and status matches
the page text, and that the criterion labels follow from it. Mark disagreements in
"Label OK?". Birth-date mentions are omitted from the quote table (they are in every
header).
## cpap_063: profile `complete_ahi15`, expected documentation_complete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1982-10-19 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2025-12-19 | |
| sleep_test_date | found | 2026-01-15 | |
| test_ordering_physician | found | Owen Castellano | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 17.1 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.6 | |
| respiratory_event_count | found | 113 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_063 | 2026-01-15 | 1 | `15-Jan-2026` |
| sleep_test_type | sleep_report_063 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_063 | Helen Okafor | 1 | `Dr. Helen Okafor` |
| recording_hours | sleep_report_063 | 6.6 | 1 | `Total sleep time: 6.6 h` |
| respiratory_event_count | sleep_report_063 | 113 | 1 | `Total apneas + hypopneas: 113` |
| respiratory_event_index | sleep_report_063 | 17.1 | 1 | `17.1 events per hour` |
| respiratory_event_index_type | sleep_report_063 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_063 | 30.0 | 2 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_063 | 10.0 | 2 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_063 | 4.0 | 2 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_063 | present | 2 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_063 | 2025-12-19 | 1 | `19-Dec-2025` |
| osa_diagnosis | problem_list_063 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_063 | Owen Castellano | 1 | `Dr. Owen Castellano` |
| sleep_test_date | followup_note_063 | 2026-01-15 | 1 | `January 15, 2026` |
| respiratory_event_index | followup_note_063 | 17.1 | 1 | `17.1 events/hour` |
| respiratory_event_index_type | followup_note_063 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_063 | present | 1 | `obstructive sleep apnea` |

### sleep_report_063 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Name: BOSCO, Lourie | DOB 19-Oct-1982 | MRN 4942620
Sleep Study Results
Study date: 15-Jan-2026
Referring physician: Dr. Owen Castellano
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts
- pulse oximetry (SpO2)

Sleep architecture
Stage   Percent of sleep
N1   15%
N2   50%
N3   17%
REM   18%
Sleep efficiency 75%; sleep latency 12 minutes; REM latency 101 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   197   26.3
Non-supine   247   6.5

Technician notes
Brief nasal cannula displacement corrected by the patient; remainder of the recording technically
adequate.
Heart rate ranged from 57 to 94 beats per minute; no sustained arrhythmia. Periodic limb movement index
11.1 per hour.

RESULTS
Total sleep time: 6.6 h
Total apneas + hypopneas: 113
AHI: 17.1 events per hour
Oxygen saturation nadir: 79%
1/2
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Name: BOSCO, Lourie | DOB 19-Oct-1982 | MRN 4942620
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an oxygen desaturation
of 4% or more.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
2/2
```

### office_note_063 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0192   02/08/2026 15:32   P.1/2
Riverside Family Medicine
Name: BOSCO, Lourie | DOB 19-Oct-1982 | MRN 4942620
Outpatient Clinic Visit
DOS: 19-Dec-2025
Provider: Dr. Owen Castellano, MD
Encounter: face-to-face, clinic

SUBJECTIVE
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. 
Medications: omeprazole 20 mg daily; cetirizine 10 mg daily; metformin 500 mg twice daily.
Past medical history: Anemia, Asthma, Atopic dermatitis, Chronic intractable migraine without aura.
Family history: noncontributory.
Social history: occasional alcohol, no tobacco; works as a truck driver.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Albuterol   inhaler as needed   continue
Atorvastatin   20 mg daily   continue
Omeprazole   20 mg daily   continue
Fluticasone   nasal spray daily   continue
Sertraline   50 mg daily   reviewed
Cetirizine   10 mg daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

OBJECTIVE
BP 119/70, HR 85, SpO2 96% on room air. BMI 29.0, neck circumference 17 in, Mallampati III.
-- Page 1 --
```
Page 2:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0192   02/08/2026 15:32   P.2/2
Riverside Family Medicine
Name: BOSCO, Lourie | DOB 19-Oct-1982 | MRN 4942620
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

ASSESSMENT AND PLAN
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Owen Castellano, MD
-- Page 2 --
```

### problem_list_063 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Patient: Lourie Bosco   DOB: 10/19/1982   MRN: 4942620
Active Problems
Problem   Onset   Status
Anemia   2015   Active
Asthma   2012   Active
Atopic dermatitis   2021   Active
Chronic intractable migraine without aura   2016   Active
Dependent drug abuse   2019   Active
Obstructive sleep apnea (G47.33)   01/15/2026   Active
1/1
```

### order_063 (order, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Name: BOSCO, Lourie | DOB 1982-10-19 | MRN 4942620
Order: Sleep Testing
Order date: 2025-12-21
Ordering provider: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Owen Castellano, MD
1/1
```

### followup_note_063 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Bosco, Lourie  (DOB October 19, 1982)  Acct# 4942620
Sleep Medicine Follow-up
Date: February 9, 2026
Clinician: Dr. Helen Okafor

Reviewed the sleep study from January 15, 2026: AHI 17.1 events/hour.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed. Equipment referral to follow.
1/1
```

## cpap_064: profile `complete_condition`, expected documentation_complete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1981-02-24 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-09-04 | |
| sleep_test_date | found | 2026-10-05 | |
| test_ordering_physician | found | Priya Raman | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | hst_type_ii | |
| sleep_test_channels | found | 7 | |
| respiratory_event_index | found | 7.4 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.5 | |
| respiratory_event_count | found | 48 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | found | ischemic heart disease\|present | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_064 | 2026-10-05 | 1 | `2026-10-05` |
| sleep_test_type | sleep_report_064 | hst_type_ii | 1 | `Unattended home sleep apnea test, Type II device (7 channels)` |
| sleep_test_channels | sleep_report_064 | 7 | 1 | `7 channels` |
| test_supervising_physician | sleep_report_064 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_064 | 6.5 | 1 | `Total recording time: 6.5 h` |
| respiratory_event_count | sleep_report_064 | 48 | 1 | `Total apneas + hypopneas: 48` |
| respiratory_event_index | sleep_report_064 | 7.4 | 1 | `7.4 events per hour` |
| respiratory_event_index_type | sleep_report_064 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_064 | 30.0 | 1 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_064 | 10.0 | 1 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_064 | 4.0 | 1 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_064 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_064 | 2026-09-04 | 1 | `2026-09-04` |
| comorbid_conditions | problem_list_064 | ischemic heart disease (present) | 1 | `Ischemic heart disease (I25.10)` |
| osa_diagnosis | problem_list_064 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_064 | Priya Raman | 1 | `Dr. Priya Raman` |

### sleep_report_064 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Patient: Camellia Dickinson   DOB: 1981-02-24   MRN: 6419154
SLEEP STUDY REPORT
Recording date: 2026-10-05
Referring physician: Dr. Priya Raman
Procedure: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreted and supervised by: Dr. Ruth Abernathy, MD (board certified, sleep
medicine)

Findings
Total recording time: 6.5 h
Total apneas + hypopneas: 48
AHI: 7.4 events per hour
Oxygen saturation nadir: 86%
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal
movement lasting >=10 seconds with >=4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
Page 1 of 1
```

### office_note_064 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0145   10/30/2026 10:39   P.1/2
Northgate Primary Care
Name: DICKINSON, Camellia | DOB 1981-02-24 | MRN 6419154
Outpatient Clinic Visit
Visit date: 2026-09-04
Provider: Dr. Priya Raman, MD
Encounter: face-to-face, clinic

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed
partner reports loud snoring and witnessed pauses in breathing. 
Medications: sertraline 50 mg daily; vitamin D3 2000 IU daily; atorvastatin 20 mg daily;
omeprazole 20 mg daily; metformin 500 mg twice daily.
Past medical history: Anemia.
Family history: noncontributory.
Social history: occasional alcohol, no tobacco; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Albuterol   inhaler as needed   continue
Atorvastatin   20 mg daily   continue
Omeprazole   20 mg daily   continue
Metformin   500 mg twice daily   continue
Page 1 of 2
```
Page 2:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0145   10/30/2026 10:39   P.2/2
Northgate Primary Care
Name: DICKINSON, Camellia | DOB 1981-02-24 | MRN 6419154
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 121/74, HR 88, SpO2 97% on room air. BMI 30.2, neck circumference 16 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Priya Raman, MD
Page 2 of 2
```

### problem_list_064 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0194   11/03/2026 09:01   P.1/1
Northgate Primary Care
Dickinson, Camellia  (DOB 02/24/1981)  Acct# 6419154
Problem List (EHR export)
- Anemia (onset 2014)
- Ischemic heart disease (I25.10)
- Obstructive sleep apnea (G47.33), added 10/05/2026
-- Page 1 --
```

### order_064 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: DICKINSON, Camellia | DOB February 24, 1981 | MRN 6419154
Order: Sleep Testing
Order date: September 5, 2026
Ordered by: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
-- Page 1 --
```

## cpap_152: profile `complete_short_ok`, expected documentation_complete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1987-08-19 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-02-16 | |
| sleep_test_date | found | 2026-03-01 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | hst_type_ii | |
| sleep_test_channels | found | 7 | |
| respiratory_event_index | found | 33.3 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 1.5 | |
| respiratory_event_count | found | 50 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_152 | 2026-03-01 | 1 | `01-Mar-2026` |
| sleep_test_type | sleep_report_152 | hst_type_ii | 1 | `Unattended home sleep apnea test, Type II device (7 channels)` |
| sleep_test_channels | sleep_report_152 | 7 | 1 | `7 channels` |
| test_supervising_physician | sleep_report_152 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_152 | 1.5 | 1 | `1.5 hours` |
| respiratory_event_count | sleep_report_152 | 50 | 1 | `50` |
| respiratory_event_index | sleep_report_152 | 33.3 | 1 | `33.3 /h` |
| respiratory_event_index_type | sleep_report_152 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_152 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_152 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_152 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_152 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_152 | 2026-02-16 | 1 | `02/16/2026` |
| osa_diagnosis | problem_list_152 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_152 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |
| sleep_test_date | followup_note_152 | 2026-03-01 | 1 | `03/01/2026` |
| respiratory_event_index | followup_note_152 | 33.3 | 1 | `33.3/h` |
| respiratory_event_index_type | followup_note_152 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_152 | present | 1 | `obstructive sleep apnea` |

### sleep_report_152 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Name: HOMENICK, Cris | DOB 19-Aug-1987 | MRN 7488919
Sleep Diagnostic Report
Study date: 01-Mar-2026
Referring physician: Dr. Grace Lindqvist
Procedure: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreted and supervised by: Dr. Ruth Abernathy, MD (board certified, sleep
medicine)

RESULTS
Parameter   Value
Total recording time   1.5 hours
Apneas + hypopneas   50
apnea-hypopnea index (AHI)   33.3 /h
SpO2 nadir   80%
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with
an oxygen desaturation of 4% or more.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
1/1
```

### office_note_152 (office_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Cris Homenick   DOB: 08/19/1987   MRN: 7488919
Outpatient Clinic Visit
DOS: 02/16/2026
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: fluticasone nasal spray daily; albuterol inhaler as needed; vitamin D3 2000 IU daily.
Past medical history: none significant.
Family history: noncontributory.
Social history: never smoker; works as a contractor.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Vitamin   D3 2000 IU daily   reviewed
Sertraline   50 mg daily   continue
Levothyroxine   75 mcg daily   continue
Atorvastatin   20 mg daily   reviewed
Cetirizine   10 mg daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 127/81, HR 77, SpO2 96% on room air. BMI 40.8, neck circumference 19 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Grace Lindqvist, MD
-- Page 1 --
```

### problem_list_152 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0163   03/18/2026 10:10   P.1/1
Northgate Primary Care
Name: HOMENICK, Cris | DOB 08/19/1987 | MRN 7488919
Problem List (EHR export)
- Obstructive sleep apnea (G47.33), added 03/01/2026
-- Page 1 --
```

### order_152 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0181   04/05/2026 17:44   P.1/1
Northgate Primary Care
Patient: Cris Homenick   DOB: 1987-08-19   MRN: 7488919
SLEEP STUDY ORDER
Order date: 2026-02-18
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine
-- Page 1 --
```

### followup_note_152 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Cris Homenick   DOB: 08/19/1987   MRN: 7488919
Results Review Visit
Date: 03/25/2026
Clinician: Dr. Ruth Abernathy

Reviewed the home sleep test from 03/01/2026: AHI 33.3/h.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed. Equipment
referral to follow.
Page 1 of 1
```

## cpap_155: profile `complete_symptom`, expected documentation_complete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1960-01-03 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-06-04 | |
| sleep_test_date | found | 2026-07-03 | |
| test_ordering_physician | found | Marcus Oyelaran | |
| test_supervising_physician | found | Victor Nakamura | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 9.3 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 5.6 | |
| respiratory_event_count | found | 52 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | found | insomnia\|present | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_155 | 2026-07-03 | 1 | `July 3, 2026` |
| sleep_test_type | sleep_report_155 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_155 | Victor Nakamura | 1 | `Dr. Victor Nakamura` |
| recording_hours | sleep_report_155 | 5.6 | 1 | `5.6 h` |
| respiratory_event_count | sleep_report_155 | 52 | 1 | `52` |
| respiratory_event_index | sleep_report_155 | 9.3 | 2 | `9.3/h` |
| respiratory_event_index_type | sleep_report_155 | AHI | 2 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_155 | 30.0 | 2 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_155 | 10.0 | 2 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_155 | 4.0 | 2 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_155 | present | 2 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_155 | 2026-06-04 | 1 | `06/04/2026` |
| sleep_symptoms | office_note_155 | insomnia (present) | 1 | `Has insomnia, waking three to four times a night.` |
| osa_diagnosis | problem_list_155 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_155 | Marcus Oyelaran | 1 | `Dr. Marcus Oyelaran` |
| sleep_test_date | followup_note_155 | 2026-07-03 | 1 | `2026-07-03` |
| respiratory_event_index | followup_note_155 | 9.3 | 1 | `9.3 events per hour` |
| respiratory_event_index_type | followup_note_155 | AHI | 1 | `AHI` |
| sleep_symptoms | followup_note_155 | insomnia (present) | 1 | `insomnia` |
| osa_diagnosis | followup_note_155 | present | 1 | `obstructive sleep apnea` |

### sleep_report_155 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Name: TRANTOW, Carolann | DOB January 3, 1960 | MRN 5103312
Sleep Diagnostic Report
Date of study: July 3, 2026
Referring physician: Dr. Marcus Oyelaran
Procedure: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreting and supervising physician: Dr. Victor Nakamura, MD

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts
- pulse oximetry (SpO2)
- leg EMG
- body position

Sleep architecture
Stage   Percent of sleep
N1   13%
N2   58%
N3   17%
REM   12%
Sleep efficiency 70%; sleep latency 33 minutes; REM latency 115 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   129   14.9
Non-supine   106   3.1

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 51 to 91 beats per minute; no sustained arrhythmia. Periodic limb movement index
3.4 per hour.

Findings
Parameter   Value
Total sleep time   5.6 h
Apneas + hypopneas   52
-- Page 1 --
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Name: TRANTOW, Carolann | DOB January 3, 1960 | MRN 5103312
apnea-hypopnea index (AHI)   9.3/h
SpO2 nadir   80%
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal movement lasting
>=10 seconds with >=4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
-- Page 2 --
```

### office_note_155 (office_note, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Trantow, Carolann  (DOB 01/03/1960)  Acct# 5103312
Outpatient Clinic Visit
Date of service: 06/04/2026
Provider: Dr. Marcus Oyelaran, MD
Encounter: face-to-face, clinic

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. Has insomnia, waking three to four times a night. 
Medications: albuterol inhaler as needed; metformin 500 mg twice daily; vitamin D3 2000 IU daily;
sertraline 50 mg daily.
Past medical history: Chronic kidney disease stage 1, Chronic kidney disease stage 2, Diabetes mellitus
type 2, Disorder of kidney due to diabetes mellitus.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a nurse.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and leg swelling,
except as noted in the history of present illness.

Exam:
BP 124/75, HR 70, SpO2 98% on room air. BMI 30.4, neck circumference 15 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Marcus Oyelaran, MD
1/1
```

### problem_list_155 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0172   08/03/2026 11:16   P.1/1
Riverside Family Medicine
Name: TRANTOW, Carolann | DOB 03-Jan-1960 | MRN 5103312
Active Problems
Problem   Onset   Status
Chronic kidney disease stage 1   2025   Active
Chronic kidney disease stage 2   2025   Active
Diabetes mellitus type 2   2012   Active
Disorder of kidney due to diabetes mellitus   2020   Active
Hyperglycemia   2025   Active
Obstructive sleep apnea (G47.33)   03-Jul-2026   Active
-- Page 1 --
```

### order_155 (order, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Patient: Carolann Trantow   DOB: 03-Jan-1960   MRN: 5103312
SLEEP STUDY ORDER
Order date: 04-Jun-2026
Ordered by: Dr. Marcus Oyelaran, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine
Signature: /s/ Dr. Marcus Oyelaran, MD
1/1
```

### followup_note_155 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Name: TRANTOW, Carolann | DOB 1960-01-03 | MRN 5103312
Results Review Visit
Date: 2026-07-27
Clinician: Dr. Victor Nakamura

Reviewed the sleep study from 2026-07-03: AHI 9.3 events per hour.
Continues to report insomnia.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed. Equipment referral to follow.
-- Page 1 --
```

## cpap_012: profile `p00_low_ahi`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | missing | planted | negation |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1961-06-08 | |
| osa_diagnosis | found | absent | |
| evaluation_visit_date | found | 2026-04-23 | |
| sleep_test_date | found | 2026-05-01 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 1.9 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.3 | |
| respiratory_event_count | found | 14 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_012 | 2026-05-01 | 1 | `May 1, 2026` |
| sleep_test_type | sleep_report_012 | hst_type_iii | 1 | `Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` |
| sleep_test_channels | sleep_report_012 | 4 | 1 | `4 channels` |
| test_supervising_physician | sleep_report_012 | Helen Okafor | 1 | `Dr. Helen Okafor` |
| recording_hours | sleep_report_012 | 7.3 | 1 | `Total recording time was 7.3 hours` |
| respiratory_event_count | sleep_report_012 | 14 | 1 | `14 apneas and hypopneas` |
| respiratory_event_index | sleep_report_012 | 1.9 | 1 | `1.9 /hr` |
| respiratory_event_index_type | sleep_report_012 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_012 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_012 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_012 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_012 | absent | 1 | `No obstructive sleep apnea` |
| evaluation_visit_date | office_note_012 | 2026-04-23 | 1 | `2026-04-23` |
| test_ordering_physician | order_012 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |
| sleep_test_date | followup_note_012 | 2026-05-01 | 1 | `05/01/2026` |
| respiratory_event_index | followup_note_012 | 1.9 | 1 | `1.9 events/hour` |
| respiratory_event_index_type | followup_note_012 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_012 | absent | 1 | `did not show obstructive sleep apnea` |

### sleep_report_012 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Purdy, Angeline  (DOB June 8, 1961)  Acct# 9544195
Sleep Diagnostic Report
Study date: May 1, 2026
Referring physician: Dr. Grace Lindqvist
Test performed: Unattended home sleep apnea test, Type III device (4 channels: nasal
airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreted and supervised by: Dr. Helen Okafor, MD (board certified, sleep medicine)

Summary of results
Total recording time was 7.3 hours, during which 14 apneas and hypopneas were
recorded, giving an apnea-hypopnea index (AHI) of 1.9 /hr. The oxygen saturation nadir
was 82%.
Oxygen desaturation index: 1.2 per hour. Central apnea index: 0.2 per hour.
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an
oxygen desaturation of 4% or more.

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)

Positional analysis
Position   Time (min)   Events/h
Supine   179   2.8
Non-supine   114   0.7

Technician notes
Brief nasal cannula displacement corrected by the patient; remainder of the recording
technically adequate.
Heart rate ranged from 60 to 93 beats per minute; no sustained arrhythmia. Periodic limb
movement index 1.4 per hour.

Impression: No obstructive sleep apnea (AHI below 5).
1/2
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Purdy, Angeline  (DOB June 8, 1961)  Acct# 9544195
Electronically signed: Dr. Helen Okafor, MD
2/2
```

### office_note_012 (office_note, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0111   05/12/2026 07:01   P.1/1
Northgate Primary Care
Patient: Angeline Purdy   DOB: 1961-06-08   MRN: 9544195
Progress Note
DOS: 2026-04-23
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

SUBJECTIVE
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: vitamin D3 2000 IU daily; omeprazole 20 mg daily; metformin 500 mg twice daily;
cetirizine 10 mg daily; fluticasone nasal spray daily.
Past medical history: Anemia, Chronic sinusitis, Diabetes mellitus type 2, Hyperglycemia.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a nurse.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and leg swelling,
except as noted in the history of present illness.

OBJECTIVE
BP 115/77, HR 84, SpO2 95% on room air. BMI 29.2, neck circumference 19 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

ASSESSMENT AND PLAN
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Grace Lindqvist, MD
Page 1 of 1
```

### problem_list_012 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Angeline Purdy   DOB: June 8, 1961   MRN: 9544195
PROBLEM LIST
- Anemia (onset 2022)
- Chronic sinusitis (onset 2020)
- Diabetes mellitus type 2 (onset 2019)
- Hyperglycemia (onset 2021)
- Hypertriglyceridemia (onset 2016)
1/1
```

### order_012 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: PURDY, Angeline | DOB 08-Jun-1961 | MRN 9544195
Diagnostic Sleep Study Requisition
Order date: 23-Apr-2026
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
Page 1 of 1
```

### followup_note_012 (followup_note, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0198   05/31/2026 11:28   P.1/1
Northgate Primary Care
Purdy, Angeline  (DOB 06/08/1961)  Acct# 9544195
Sleep Medicine Follow-up
Date: 05/14/2026
Clinician: Dr. Grace Lindqvist

Reviewed the home sleep test from 05/01/2026: AHI 1.9 events/hour.
Assessment: Sleep study did not show obstructive sleep apnea.
Plan: no positive airway pressure therapy indicated; sleep hygiene reviewed.
-- Page 1 --
```

## cpap_050: profile `p00_no_dx`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | unclear | ambiguous |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1985-11-11 | |
| osa_diagnosis | unusable |  | |
| evaluation_visit_date | found | 2026-04-25 | |
| sleep_test_date | found | 2026-05-13 | |
| test_ordering_physician | found | Owen Castellano | |
| test_supervising_physician | found | Samuel Brightwater | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 50.1 | |
| respiratory_event_index_type | found | RDI | |
| recording_hours | found | 5.1 | |
| respiratory_event_count | found | 256 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_050 | 2026-05-13 | 1 | `2026-05-13` |
| sleep_test_type | sleep_report_050 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_050 | Samuel Brightwater | 1 | `Dr. Samuel Brightwater` |
| recording_hours | sleep_report_050 | 5.1 | 1 | `Total sleep time: 5.1 h` |
| respiratory_event_count | sleep_report_050 | 256 | 1 | `Total apneas + hypopneas: 256` |
| respiratory_event_index | sleep_report_050 | 50.1 | 1 | `50.1/h` |
| respiratory_event_index_type | sleep_report_050 | RDI | 1 | `RDI` |
| hypopnea_airflow_reduction_pct | sleep_report_050 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_050 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_050 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_050 | (mentioned, no usable value) | 1 | `Results forwarded to the ordering physician for interpretation.` |
| evaluation_visit_date | office_note_050 | 2026-04-25 | 1 | `04/25/2026` |
| test_ordering_physician | order_050 | Owen Castellano | 1 | `Dr. Owen Castellano` |
| sleep_test_date | followup_note_050 | 2026-05-13 | 1 | `May 13, 2026` |
| respiratory_event_index | followup_note_050 | 50.1 | 1 | `50.1 events/hour` |
| respiratory_event_index_type | followup_note_050 | RDI | 1 | `RDI` |
| osa_diagnosis | followup_note_050 | (mentioned, no usable value) | 1 | `sleep study reviewed; formal interpretation pending.` |

### sleep_report_050 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Summit Sleep Laboratory
Patient: Ursula Prohaska   DOB: 1985-11-11   MRN: 5339349
Sleep Diagnostic Report
Date of study: 2026-05-13
Referring physician: Dr. Owen Castellano
Test performed: Attended in-laboratory polysomnography (PSG)
Setting: Summit Sleep Laboratory
Interpreting and supervising physician: Dr. Samuel Brightwater, MD

Findings
Total sleep time: 5.1 h
Total apneas + hypopneas: 256
RDI: 50.1/h
Oxygen saturation nadir: 82%
ODI (4%): 35.1/h
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with
an oxygen desaturation of 4% or more.

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts
- pulse oximetry (SpO2)
- leg EMG

Sleep architecture
Stage   Percent of sleep
N1   8%
N2   61%
N3   7%
REM   24%
Sleep efficiency 74%; sleep latency 14 minutes; REM latency 140 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   192   80.5
Non-supine   207   23.9

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 55 to 109 beats per minute; no sustained arrhythmia. Periodic
limb movement index 6.0 per hour.

Impression: Results forwarded to the ordering physician for interpretation.
Electronically signed: Dr. Samuel Brightwater, MD
Page 1 of 1
```

### office_note_050 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0186   06/10/2026 10:44   P.1/2
Harbor View Internal Medicine
Patient: Ursula Prohaska   DOB: 11/11/1985   MRN: 5339349
OFFICE VISIT NOTE
DOS: 04/25/2026
Provider: Dr. Owen Castellano, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Metformin   500 mg twice daily   continue
Fluticasone   nasal spray daily   reviewed
Omeprazole   20 mg daily   continue
Atorvastatin   20 mg daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.
Medications: sertraline 50 mg daily; cetirizine 10 mg daily; albuterol inhaler as needed; metformin 500 mg
twice daily.
Past medical history: Anemia, Chronic intractable migraine without aura, Dependent drug abuse, Impacted
molars.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a truck driver.

Exam:
BP 120/74, HR 71, SpO2 98% on room air. BMI 32.0, neck circumference 16 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
-- Page 1 --
```
Page 2:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0186   06/10/2026 10:44   P.2/2
Harbor View Internal Medicine
Patient: Ursula Prohaska   DOB: 11/11/1985   MRN: 5339349
Electronically signed by Dr. Owen Castellano, MD
-- Page 2 --
```

### problem_list_050 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: PROHASKA, Ursula | DOB 11-Nov-1985 | MRN 5339349
Problem List (EHR export)
- Anemia (onset 2019)
- Chronic intractable migraine without aura (onset 2021)
- Dependent drug abuse (onset 2014)
- Impacted molars (onset 2013)
1/1
```

### order_050 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0150   06/10/2026 13:26   P.1/1
Harbor View Internal Medicine
Name: PROHASKA, Ursula | DOB 11/11/1985 | MRN 5339349
Diagnostic Sleep Study Requisition
Order date: 04/26/2026
Ordered by: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine
Signature: /s/ Dr. Owen Castellano, MD
1/1
```

### followup_note_050 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Prohaska, Ursula  (DOB November 11, 1985)  Acct# 5339349
Sleep Medicine Follow-up
Date: June 9, 2026
Clinician: Dr. Owen Castellano

Reviewed the sleep study from May 13, 2026: RDI 50.1 events/hour.
Assessment: sleep study reviewed; formal interpretation pending.
Plan: follow up after the interpreting physician's report.
Page 1 of 1
```

## cpap_083: profile `p01_absent`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | missing | absent |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1988-11-17 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | not_found |  | |
| sleep_test_date | found | 2026-08-10 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 41.4 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.0 | |
| respiratory_event_count | found | 290 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_083 | 2026-08-10 | 1 | `August 10, 2026` |
| sleep_test_type | sleep_report_083 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_083 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_083 | 7.0 | 2 | `Total sleep time was 7.0 hours` |
| respiratory_event_count | sleep_report_083 | 290 | 2 | `290 apneas and hypopneas` |
| respiratory_event_index | sleep_report_083 | 41.4 | 2 | `41.4 events per hour` |
| respiratory_event_index_type | sleep_report_083 | AHI | 2 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_083 | 30.0 | 2 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_083 | 10.0 | 2 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_083 | 4.0 | 2 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_083 | present | 2 | `obstructive sleep apnea` |
| osa_diagnosis | problem_list_083 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_083 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |

### sleep_report_083 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Kihn, Oleta  (DOB November 17, 1988)  Acct# 6466834
SLEEP STUDY REPORT
Date of study: August 10, 2026
Referring physician: Dr. Grace Lindqvist
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreted and supervised by: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts
- pulse oximetry (SpO2)
- leg EMG
- body position

Sleep architecture
Stage   Percent of sleep
N1   10%
N2   70%
N3   5%
REM   15%
Sleep efficiency 83%; sleep latency 12 minutes; REM latency 100 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   148   66.9
Non-supine   113   23.5

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 55 to 105 beats per minute; no sustained arrhythmia. Periodic limb
movement index 9.4 per hour.
1/2
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Kihn, Oleta  (DOB November 17, 1988)  Acct# 6466834

Summary of results
Total sleep time was 7.0 hours, during which 290 apneas and hypopneas were recorded,
giving an apnea-hypopnea index (AHI) of 41.4 events per hour. The oxygen saturation
nadir was 81%.
Oxygen desaturation index: 35.6 per hour. Central apnea index: 1.4 per hour.
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal
movement lasting >=10 seconds with >=4% oxygen desaturation.

Impression: Severe obstructive sleep apnea.
Electronically signed: Dr. Ruth Abernathy, MD
2/2
```

### office_note_083 (office_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: KIHN, Oleta | DOB 1988-11-17 | MRN 6466834
OFFICE VISIT NOTE
Visit date: 2026-07-02
Provider: Dr. Grace Lindqvist, MD
Encounter: face-to-face, clinic

History of present illness:
Follow-up visit for routine health. Medications reviewed and refilled. 
Medications: fluticasone nasal spray daily; levothyroxine 75 mcg daily.
Past medical history: none significant.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as an accountant.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and leg swelling,
except as noted in the history of present illness.

Exam:
BP 123/81, HR 63, SpO2 98% on room air. BMI 35.4, neck circumference 19 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Stable. Continue current medications. Return in 6 months.
Electronically signed by Dr. Grace Lindqvist, MD
Page 1 of 1
```

### problem_list_083 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: KIHN, Oleta | DOB 1988-11-17 | MRN 6466834
PROBLEM LIST
- Obstructive sleep apnea (G47.33), added 2026-08-10
1/1
```

### order_083 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0138   08/27/2026 15:40   P.1/1
Northgate Primary Care
Name: KIHN, Oleta | DOB November 17, 1988 | MRN 6466834
Order: Sleep Testing
Order date: July 4, 2026
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
1/1
```

## cpap_021: profile `p01_after_test`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | missing | planted | eval_after_test |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1953-03-09 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-05-28 | |
| sleep_test_date | found | 2026-05-15 | |
| test_ordering_physician | found | Priya Raman | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | hst_type_iv | |
| sleep_test_channels | found | 3 | |
| respiratory_event_index | found | 43.3 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.6 | |
| respiratory_event_count | found | 286 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_021 | 2026-05-15 | 1 | `15-May-2026` |
| sleep_test_type | sleep_report_021 | hst_type_iv | 1 | `Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` |
| sleep_test_channels | sleep_report_021 | 3 | 1 | `3 channels` |
| test_supervising_physician | sleep_report_021 | Ruth Abernathy | 1 | `Ruth Abernathy` |
| recording_hours | sleep_report_021 | 6.6 | 1 | `Total recording time was 6.6 h` |
| respiratory_event_count | sleep_report_021 | 286 | 1 | `286 apneas and hypopneas` |
| respiratory_event_index | sleep_report_021 | 43.3 | 1 | `43.3 events/hour` |
| respiratory_event_index_type | sleep_report_021 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_021 | 30.0 | 1 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_021 | 10.0 | 1 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_021 | 4.0 | 1 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_021 | present | 1 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_021 | 2026-05-28 | 1 | `May 28, 2026` |
| osa_diagnosis | problem_list_021 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_021 | Priya Raman | 1 | `Dr. Priya Raman` |
| sleep_test_date | followup_note_021 | 2026-05-15 | 1 | `15-May-2026` |
| respiratory_event_index | followup_note_021 | 43.3 | 1 | `43.3 events per hour` |
| respiratory_event_index_type | followup_note_021 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_021 | present | 1 | `obstructive sleep apnea` |

### sleep_report_021 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Summit Sleep Laboratory   TEL (555) 0110   05/26/2026 13:59   P.1/1
Summit Sleep Laboratory
Ruecker, Johnetta  (DOB 09-Mar-1953)  Acct# 9967864
Sleep Diagnostic Report
Study date: 15-May-2026
Referring physician: Dr. Priya Raman
Test performed: Unattended home sleep apnea test, Type IV device recording 3 channels
(airflow, SpO2, heart rate)
Setting: patient home
Interpreted and supervised by: Ruth Abernathy, MD, Diplomate in Sleep Medicine

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)

Positional analysis
Position   Time (min)   Events/h
Supine   89   69.7
Non-supine   180   24.0

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 48 to 101 beats per minute; no sustained arrhythmia. Periodic
limb movement index 5.9 per hour.

Summary of results
Total recording time was 6.6 h, during which 286 apneas and hypopneas were recorded,
giving an apnea-hypopnea index (AHI) of 43.3 events/hour. The oxygen saturation nadir
was 79%.
Oxygen desaturation index: 40.2 per hour. Central apnea index: 0.5 per hour.
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal
movement lasting >=10 seconds with >=4% oxygen desaturation.

Impression: Severe obstructive sleep apnea.
Electronically signed: Dr. Ruth Abernathy, MD
-- Page 1 --
```

### office_note_021 (office_note, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0179   05/26/2026 11:15   P.1/1
Harbor View Internal Medicine
Patient: Johnetta Ruecker   DOB: March 9, 1953   MRN: 9967864
Progress Note
Date of service: May 28, 2026
Provider: Dr. Priya Raman, MD
Encounter: face-to-face, clinic

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Cetirizine   10 mg daily   continue
Levothyroxine   75 mcg daily   continue
Vitamin   D3 2000 IU daily   continue
Atorvastatin   20 mg daily   continue
Fluticasone   nasal spray daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.
Medications: sertraline 50 mg daily; atorvastatin 20 mg daily.
Past medical history: Chronic intractable migraine without aura, Dependent drug abuse, Osteoarthritis of hip.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a teacher.

Exam:
BP 122/71, HR 87, SpO2 97% on room air. BMI 33.6, neck circumference 16 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Priya Raman, MD
-- Page 1 --
```

### problem_list_021 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Patient: Johnetta Ruecker   DOB: 1953-03-09   MRN: 9967864
Problem List (EHR export)
- Chronic intractable migraine without aura (onset 2022)
- Dependent drug abuse (onset 2022)
- Osteoarthritis of hip (onset 2010)
- Obstructive sleep apnea (G47.33), added 2026-05-15
-- Page 1 --
```

### order_021 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0126   05/29/2026 17:32   P.1/1
Harbor View Internal Medicine
Ruecker, Johnetta  (DOB 1953-03-09)  Acct# 9967864
Order: Sleep Testing
Order date: 2026-05-13
Ordering provider: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Page 1 of 1
```

### followup_note_021 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: RUECKER, Johnetta | DOB 09-Mar-1953 | MRN 9967864
Telephone Encounter
Date: 10-Jun-2026
Clinician: Dr. Priya Raman

Called patient to review the home sleep test from 15-May-2026: AHI 43.3 events per
hour.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed.
Equipment referral to follow.
-- Page 1 --
```

## cpap_102: profile `p01_undated`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | unclear | ambiguous |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1953-01-21 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | unusable |  | |
| sleep_test_date | found | 2026-07-27 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 6.2 | |
| respiratory_event_index_type | found | RDI | |
| recording_hours | found | 6.3 | |
| respiratory_event_count | found | 39 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | found | excessive daytime sleepiness\|present | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_102 | 2026-07-27 | 1 | `July 27, 2026` |
| sleep_test_type | sleep_report_102 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_102 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_102 | 6.3 | 1 | `Total sleep time: 378 minutes` |
| respiratory_event_count | sleep_report_102 | 39 | 1 | `Total apneas + hypopneas: 39` |
| respiratory_event_index | sleep_report_102 | 6.2 | 1 | `6.2/h` |
| respiratory_event_index_type | sleep_report_102 | RDI | 1 | `RDI` |
| hypopnea_airflow_reduction_pct | sleep_report_102 | 30.0 | 1 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_102 | 10.0 | 1 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_102 | 4.0 | 1 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_102 | present | 1 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_102 | (mentioned, no usable value) | 1 | `Visit date: __________` |
| sleep_symptoms | office_note_102 | excessive daytime sleepiness (present) | 1 | `Notes falling asleep while reading and watching TV (excessive daytime sleepiness), ESS 12.` |
| osa_diagnosis | problem_list_102 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_102 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |
| sleep_test_date | followup_note_102 | 2026-07-27 | 1 | `27-Jul-2026` |
| respiratory_event_index | followup_note_102 | 6.2 | 1 | `6.2/h` |
| respiratory_event_index_type | followup_note_102 | RDI | 1 | `RDI` |
| sleep_symptoms | followup_note_102 | excessive daytime sleepiness (present) | 1 | `excessive daytime sleepiness` |
| osa_diagnosis | followup_note_102 | present | 1 | `obstructive sleep apnea` |

### sleep_report_102 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Keebler, Halina  (DOB January 21, 1953)  Acct# 1739260
Sleep Study Results
Date of study: July 27, 2026
Referring physician: Dr. Grace Lindqvist
Test performed: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreting and supervising physician: Dr. Ruth Abernathy, MD

Findings
Total sleep time: 378 minutes
Total apneas + hypopneas: 39
RDI: 6.2/h
Oxygen saturation nadir: 81%
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal
movement lasting >=10 seconds with >=4% oxygen desaturation.

Impression: Mild obstructive sleep apnea.
Electronically signed: Dr. Ruth Abernathy, MD
-- Page 1 --
```

### office_note_102 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0190   08/10/2026 14:29   P.1/2
Northgate Primary Care
Name: KEEBLER, Halina | DOB January 21, 1953 | MRN 1739260
Progress Note
Visit date: __________
Provider: Dr. Grace Lindqvist, MD
Encounter: face-to-face, clinic

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. Notes falling asleep while reading and
watching TV (excessive daytime sleepiness), ESS 12. 

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Atorvastatin   20 mg daily   reviewed
Sertraline   50 mg daily   continue
Cetirizine   10 mg daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.
Medications: fluticasone nasal spray daily; levothyroxine 75 mcg daily; atorvastatin 20 mg
daily; metformin 500 mg twice daily; sertraline 50 mg daily.
Past medical history: Anemia, Chronic sinusitis, Diabetes mellitus type 2,
Hypertriglyceridemia.
1/2
```
Page 2:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0190   08/10/2026 14:29   P.2/2
Northgate Primary Care
Name: KEEBLER, Halina | DOB January 21, 1953 | MRN 1739260
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a contractor.

Exam:
BP 123/76, HR 86, SpO2 96% on room air. BMI 30.9, neck circumference 17 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Grace Lindqvist, MD
2/2
```

### problem_list_102 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: KEEBLER, Halina | DOB January 21, 1953 | MRN 1739260
Problem List (EHR export)
- Anemia (onset 2024)
- Chronic sinusitis (onset 2025)
- Diabetes mellitus type 2 (onset 2023)
- Hypertriglyceridemia (onset 2020)
- Metabolic syndrome X (onset 2015)
- Obstructive sleep apnea (G47.33), added July 27, 2026
-- Page 1 --
```

### order_102 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: KEEBLER, Halina | DOB 1953-01-21 | MRN 1739260
Order: Sleep Testing
Order date: 2026-06-29
Ordering provider: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
-- Page 1 --
```

### followup_note_102 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: KEEBLER, Halina | DOB 21-Jan-1953 | MRN 1739260
Sleep Medicine Follow-up
Date: 16-Aug-2026
Clinician: Dr. Ruth Abernathy

Reviewed the sleep study from 27-Jul-2026: RDI 6.2/h.
Continues to report excessive daytime sleepiness.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed. Equipment
referral to follow.
-- Page 1 --
```

## cpap_188: profile `p02_absent`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | missing | absent |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1992-01-04 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-05-19 | |
| sleep_test_date | found | 2026-06-20 | |
| test_ordering_physician | not_found |  | |
| test_supervising_physician | found | Samuel Brightwater | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 54.5 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.7 | |
| respiratory_event_count | found | 365 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_188 | 2026-06-20 | 1 | `2026-06-20` |
| sleep_test_type | sleep_report_188 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_188 | Samuel Brightwater | 1 | `Dr. Samuel Brightwater` |
| recording_hours | sleep_report_188 | 6.7 | 1 | `Total sleep time: 6.7 h` |
| respiratory_event_count | sleep_report_188 | 365 | 1 | `Total apneas + hypopneas: 365` |
| respiratory_event_index | sleep_report_188 | 54.5 | 1 | `54.5 /hr` |
| respiratory_event_index_type | sleep_report_188 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_188 | 30.0 | 1 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_188 | 10.0 | 1 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_188 | 4.0 | 1 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_188 | present | 1 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_188 | 2026-05-19 | 1 | `19-May-2026` |
| osa_diagnosis | problem_list_188 | present | 1 | `Obstructive sleep apnea (G47.33)` |

### sleep_report_188 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Lakeshore Sleep Disorders Center   TEL (555) 0171   07/01/2026 10:01   P.1/1
Lakeshore Sleep Disorders Center
Patient: Keven Wisozk   DOB: 1992-01-04   MRN: 2250481
Sleep Study Results
Date of study: 2026-06-20
Referring physician: Dr. Marcus Oyelaran
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreted and supervised by: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

Findings
Total sleep time: 6.7 h
Total apneas + hypopneas: 365
AHI: 54.5 /hr
Oxygen saturation nadir: 88%
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal movement lasting
>=10 seconds with >=4% oxygen desaturation.

Impression: Severe obstructive sleep apnea.
Electronically signed: Dr. Samuel Brightwater, MD
-- Page 1 --
```

### office_note_188 (office_note, text_layer, 2 page(s))

Page 1:

```text
Riverside Family Medicine
Wisozk, Keven  (DOB 04-Jan-1992)  Acct# 2250481
Outpatient Clinic Visit
Visit date: 19-May-2026
Provider: Dr. Marcus Oyelaran, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. 
Medications: omeprazole 20 mg daily; sertraline 50 mg daily; atorvastatin 20 mg daily.
Past medical history: Anemia, Chronic sinusitis, Loss of teeth.
Family history: noncontributory.
Social history: never smoker; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Sertraline   50 mg daily   continue
Atorvastatin   20 mg daily   continue
Vitamin   D3 2000 IU daily   reviewed
Fluticasone   nasal spray daily   continue
Omeprazole   20 mg daily   reviewed
Cetirizine   10 mg daily   reviewed
Page 1 of 2
```
Page 2:

```text
Riverside Family Medicine
Wisozk, Keven  (DOB 04-Jan-1992)  Acct# 2250481
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 120/82, HR 78, SpO2 96% on room air. BMI 38.9, neck circumference 19 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study recommended; order to follow.
Electronically signed by Dr. Marcus Oyelaran, MD
Page 2 of 2
```

### problem_list_188 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0150   07/23/2026 12:48   P.1/1
Riverside Family Medicine
Patient: Keven Wisozk   DOB: 04-Jan-1992   MRN: 2250481
Problem List (EHR export)
Problem   Onset   Status
Anemia   2015   Active
Chronic sinusitis   2021   Active
Loss of teeth   2019   Active
Obstructive sleep apnea (G47.33)   20-Jun-2026   Active
1/1
```

## cpap_019: profile `p02_ambiguous`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted | messy_format |
| CPAP-01 | met | planted | messy_format |
| CPAP-02 | unclear | ambiguous | messy_format |
| CPAP-03 | met | planted | messy_format |
| CPAP-04 | met | planted | messy_format |
| CPAP-05 | missing | planted | messy_format |
| CPAP-06 | met | planted | messy_format |
| CPAP-07 | met | planted | messy_format |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1984-12-27 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-05-07 | |
| sleep_test_date | found | 2026-06-01 | |
| test_ordering_physician | unusable |  | |
| test_supervising_physician | found | Samuel Brightwater | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 27.9 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 5.5 | |
| respiratory_event_count | found | 153 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_019 | 2026-06-01 | 1 | `06/01/2026` |
| sleep_test_type | sleep_report_019 | hst_type_iii | 1 | `HSAT type III (4 ch: airflow/effort/HR/SpO2)` |
| sleep_test_channels | sleep_report_019 | 4 | 1 | `4 ch` |
| test_supervising_physician | sleep_report_019 | Samuel Brightwater | 1 | `Samuel Brightwater` |
| recording_hours | sleep_report_019 | 5.5 | 1 | `5.5 hrs` |
| respiratory_event_count | sleep_report_019 | 153 | 1 | `153` |
| respiratory_event_index | sleep_report_019 | 27.9 | 1 | `27.9 ev/hr` |
| respiratory_event_index_type | sleep_report_019 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_019 | 30.0 | 1 | `>=30% airflow drop` |
| hypopnea_min_duration_seconds | sleep_report_019 | 10.0 | 1 | `>=10s` |
| hypopnea_desaturation_pct | sleep_report_019 | 4.0 | 1 | `>=4% desat` |
| osa_diagnosis | sleep_report_019 | present | 1 | `OSA` |
| evaluation_visit_date | office_note_019 | 2026-05-07 | 1 | `05/07/2026` |
| osa_diagnosis | problem_list_019 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_019 | (mentioned, no usable value) | 1 | `Ordering provider: ________ (signature missing; requested via sleep clinic)` |

### sleep_report_019 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Lakeshore Sleep Disorders Center   TEL (555) 0199   06/16/2026 13:56   P.1/1
Lakeshore Sleep Disorders Center
Jenkins, Sherwood  (DOB 12/27/1984)  Acct# 6740786
sleep study rpt
Date of study: 06/01/2026
Referring physician: Dr. Owen Castellano
Procedure: HSAT type III (4 ch: airflow/effort/HR/SpO2)
Setting: patient home
Interpreting and supervising physician: Samuel Brightwater, MD, Diplomate in Sleep Medicine

Summary of results
Parameter   Value
Total recording time   5.5 hrs
Apneas + hypopneas   153
apnea-hypopnea index (AHI)   27.9 ev/hr
SpO2 nadir   85%
Oxygen desaturation index (ODI)   19.2 /h
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Imp: OSA, moderate (G47.33)
Electronically signed: Dr. Samuel Brightwater, MD
Page 1 of 1
```

### office_note_019 (office_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: JENKINS, Sherwood | DOB 12/27/1984 | MRN 6740786
office visit
DOS: 05/07/2026
Provider: Dr. Owen Castellano, MD
Visit type: in-person office visit

History of present illness:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: omeprazole 20 mg daily; albuterol inhaler as needed.
Past medical history: Anemia, Chronic kidney disease stage 1, Disorder of kidney due to
diabetes mellitus, Loss of teeth.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a contractor.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and
leg swelling, except as noted in the history of present illness.

Exam:
BP 116/82, HR 63, SpO2 96% on room air. BMI 31.8, neck circumference 18 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Owen Castellano, MD
1/1
```

### problem_list_019 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Sherwood Jenkins   DOB: 12/27/1984   MRN: 6740786
Problem List (EHR export)
- Anemia (onset 2014)
- Chronic kidney disease stage 1 (onset 2018)
- Disorder of kidney due to diabetes mellitus (onset 2015)
- Loss of teeth (onset 2019)
- Obstructive sleep apnea (G47.33), added 06/01/2026
Page 1 of 1
```

### order_019 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Jenkins, Sherwood  (DOB 12/27/1984)  Acct# 6740786
Order: Sleep Testing
Order date: 05/07/2026
Ordering provider: ________ (signature missing; requested via sleep clinic)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine
-- Page 1 --
```

## cpap_164: profile `p03_oximetry`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted | messy_format |
| CPAP-01 | met | planted | messy_format |
| CPAP-02 | met | planted | messy_format |
| CPAP-03 | missing | planted | messy_format |
| CPAP-04 | met | planted | messy_format |
| CPAP-05 | missing | planted | messy_format |
| CPAP-06 | met | planted | messy_format |
| CPAP-07 | met | planted | messy_format |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1991-02-15 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-02-21 | |
| sleep_test_date | found | 2026-03-28 | |
| test_ordering_physician | found | Rahul Mehra | |
| test_supervising_physician | found | Samuel Brightwater | |
| sleep_test_type | found | home_pulse_oximetry | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 38.7 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 5.6 | |
| respiratory_event_count | found | 217 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_164 | 2026-03-28 | 1 | `03/28/2026` |
| sleep_test_type | sleep_report_164 | home_pulse_oximetry | 1 | `overnight home oximetry` |
| test_supervising_physician | sleep_report_164 | Samuel Brightwater | 1 | `Samuel Brightwater` |
| recording_hours | sleep_report_164 | 5.6 | 1 | `Total recording time: 5.6 hrs` |
| respiratory_event_count | sleep_report_164 | 217 | 1 | `Total apneas + hypopneas: 217` |
| respiratory_event_index | sleep_report_164 | 38.7 | 1 | `38.7/h` |
| respiratory_event_index_type | sleep_report_164 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_164 | 30.0 | 1 | `>=30% airflow drop` |
| hypopnea_min_duration_seconds | sleep_report_164 | 10.0 | 1 | `>=10s` |
| hypopnea_desaturation_pct | sleep_report_164 | 4.0 | 1 | `>=4% desat` |
| osa_diagnosis | sleep_report_164 | present | 1 | `OSA` |
| evaluation_visit_date | office_note_164 | 2026-02-21 | 1 | `02/21/2026` |
| osa_diagnosis | problem_list_164 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_164 | Rahul Mehra | 1 | `Dr. Rahul Mehra` |

### sleep_report_164 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Summit Sleep Laboratory
Patient: Luigi Bruen   DOB: 02/15/1991   MRN: 9894804
sleep study rpt
Study date: 03/28/2026
Referring physician: Dr. Rahul Mehra
Study type: overnight home oximetry
Setting: patient home
Interpreted and supervised by: Samuel Brightwater, MD, Diplomate in Sleep Medicine

RESULTS
Total recording time: 5.6 hrs
Total apneas + hypopneas: 217
AHI= 38.7/h
Oxygen saturation nadir: 85%
ODI (4%): 35.8/h
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate
- body position

Positional analysis
Position   Time (min)   Events/h
Supine   150   49.4
Non-supine   122   28.7

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 60 to 93 beats per minute; no sustained arrhythmia. Periodic limb movement index
8.0 per hour.

Imp: OSA, severe (G47.33)
Electronically signed: Dr. Samuel Brightwater, MD
-- Page 1 --
```

### office_note_164 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0187   04/16/2026 11:38   P.1/2
Harbor View Internal Medicine
Name: BRUEN, Luigi | DOB 02/15/1991 | MRN 9894804
office visit
Date of service: 02/21/2026
Provider: Dr. Rahul Mehra, MD
Encounter: face-to-face, clinic

History of present illness:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: levothyroxine 75 mcg daily; omeprazole 20 mg daily; atorvastatin 20 mg daily.
Past medical history: none significant.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a truck driver.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Atorvastatin   20 mg daily   continue
Metformin   500 mg twice daily   continue
Sertraline   50 mg daily   reviewed
Levothyroxine   75 mcg daily   continue
Vitamin   D3 2000 IU daily   reviewed
Albuterol   inhaler as needed   reviewed
Page 1 of 2
```
Page 2:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0187   04/16/2026 11:38   P.2/2
Harbor View Internal Medicine
Name: BRUEN, Luigi | DOB 02/15/1991 | MRN 9894804
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 123/81, HR 65, SpO2 96% on room air. BMI 27.9, neck circumference 19 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Rahul Mehra, MD
Page 2 of 2
```

### problem_list_164 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Patient: Luigi Bruen   DOB: 2/15/91   MRN: 9894804
PROBLEM LIST
Problem   Onset   Status
Obstructive sleep apnea (G47.33)   3/28/26   Active
1/1
```

### order_164 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0149   04/30/2026 17:02   P.1/1
Harbor View Internal Medicine
Bruen, Luigi  (DOB 2/15/91)  Acct# 9894804
SLEEP STUDY ORDER
Order date: 2/23/26
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine
Signature: /s/ Dr. Rahul Mehra, MD
1/1
```

## cpap_049: profile `p03_type4_2ch`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | missing | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1987-12-22 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-08-10 | |
| sleep_test_date | found | 2026-08-19 | |
| test_ordering_physician | found | Priya Raman | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | hst_type_iv | |
| sleep_test_channels | found | 2 | |
| respiratory_event_index | found | 6.1 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 4.5 | |
| respiratory_event_count | found | 27 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | found | hypertension\|present | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_049 | 2026-08-19 | 1 | `08/19/2026` |
| sleep_test_type | sleep_report_049 | hst_type_iv | 1 | `Unattended home sleep apnea test, Type IV device recording 2 channels (SpO2, heart rate)` |
| sleep_test_channels | sleep_report_049 | 2 | 1 | `2 channels` |
| test_supervising_physician | sleep_report_049 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_049 | 4.5 | 1 | `Total recording time: 4.5 hours` |
| respiratory_event_count | sleep_report_049 | 27 | 1 | `Total apneas + hypopneas: 27` |
| respiratory_event_index | sleep_report_049 | 6.1 | 1 | `6.1 events per hour` |
| respiratory_event_index_type | sleep_report_049 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_049 | 30.0 | 2 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_049 | 10.0 | 2 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_049 | 4.0 | 2 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_049 | present | 2 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_049 | 2026-08-10 | 1 | `August 10, 2026` |
| comorbid_conditions | problem_list_049 | hypertension (present) | 1 | `Essential hypertension (I10)` |
| osa_diagnosis | problem_list_049 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_049 | Priya Raman | 1 | `Dr. Priya Raman` |

### sleep_report_049 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Name: KSHLERIN, Joyce | DOB 12/22/1987 | MRN 3074821
Sleep Study Results
Date of study: 08/19/2026
Referring physician: Dr. Priya Raman
Procedure: Unattended home sleep apnea test, Type IV device recording 2 channels
(SpO2, heart rate)
Setting: patient home
Interpreted and supervised by: Dr. Ruth Abernathy, MD

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate
- body position

Positional analysis
Position   Time (min)   Events/h
Supine   114   10.3
Non-supine   195   2.0

Technician notes
Study started and ended without interruption. Signal quality adequate on all channels.
Patient reported a typical night of sleep.
Heart rate ranged from 48 to 88 beats per minute; no sustained arrhythmia. Periodic limb
movement index 11.6 per hour.

Findings
Total recording time: 4.5 hours
Total apneas + hypopneas: 27
AHI: 6.1 events per hour
Oxygen saturation nadir: 80%
ODI (4%): 5.7/h
-- Page 1 --
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Name: KSHLERIN, Joyce | DOB 12/22/1987 | MRN 3074821
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an
oxygen desaturation of 4% or more.

Impression: Mild obstructive sleep apnea.
Electronically signed: Dr. Ruth Abernathy, MD
-- Page 2 --
```

### office_note_049 (office_note, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Kshlerin, Joyce  (DOB December 22, 1987)  Acct# 3074821
OFFICE VISIT NOTE
Date of service: August 10, 2026
Provider: Dr. Priya Raman, MD
Visit type: in-person office visit

SUBJECTIVE
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: vitamin D3 2000 IU daily; atorvastatin 20 mg daily; levothyroxine 75 mcg daily; metformin 500
mg twice daily; cetirizine 10 mg daily.
Past medical history: Chronic sinusitis.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a contractor.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Fluticasone   nasal spray daily   continue
Vitamin   D3 2000 IU daily   continue
Albuterol   inhaler as needed   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

OBJECTIVE
BP 123/79, HR 86, SpO2 96% on room air. BMI 32.5, neck circumference 15 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

ASSESSMENT AND PLAN
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Priya Raman, MD
Page 1 of 1
```

### problem_list_049 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0130   09/12/2026 12:10   P.1/1
Harbor View Internal Medicine
Patient: Joyce Kshlerin   DOB: December 22, 1987   MRN: 3074821
PROBLEM LIST
Problem   Onset   Status
Chronic sinusitis   2018   Active
Essential hypertension (I10)   2014   Active
Obstructive sleep apnea (G47.33)   August 19, 2026   Active
1/1
```

### order_049 (order, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Patient: Joyce Kshlerin   DOB: 22-Dec-1987   MRN: 3074821
Order: Sleep Testing
Order date: 12-Aug-2026
Ordering provider: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Priya Raman, MD
Page 1 of 1
```

## cpap_100: profile `p03_unspecified`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | unclear | ambiguous |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1984-06-13 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2025-12-21 | |
| sleep_test_date | found | 2026-01-24 | |
| test_ordering_physician | found | Elena Petrova | |
| test_supervising_physician | found | Victor Nakamura | |
| sleep_test_type | found | home_test_unspecified_type | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 13.9 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.4 | |
| respiratory_event_count | found | 103 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | found | history of stroke\|present | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_100 | 2026-01-24 | 1 | `01/24/2026` |
| sleep_test_type | sleep_report_100 | home_test_unspecified_type | 1 | `Home sleep test` |
| test_supervising_physician | sleep_report_100 | Victor Nakamura | 1 | `Victor Nakamura` |
| recording_hours | sleep_report_100 | 7.4 | 1 | `7.4 hours` |
| respiratory_event_count | sleep_report_100 | 103 | 1 | `103` |
| respiratory_event_index | sleep_report_100 | 13.9 | 1 | `13.9 /h` |
| respiratory_event_index_type | sleep_report_100 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_100 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_100 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_100 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_100 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_100 | 2025-12-21 | 1 | `2025-12-21` |
| comorbid_conditions | problem_list_100 | history of stroke (present) | 1 | `History of stroke (Z86.73)` |
| osa_diagnosis | problem_list_100 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_100 | Elena Petrova | 1 | `Dr. Elena Petrova` |
| sleep_test_date | followup_note_100 | 2026-01-24 | 1 | `24-Jan-2026` |
| respiratory_event_index | followup_note_100 | 13.9 | 1 | `13.9 events per hour` |
| respiratory_event_index_type | followup_note_100 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_100 | present | 1 | `obstructive sleep apnea` |

### sleep_report_100 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Summit Sleep Laboratory
Patient: Blake Kohler   DOB: 06/13/1984   MRN: 1610841
SLEEP STUDY REPORT
Date of study: 01/24/2026
Referring physician: Dr. Elena Petrova
Study type: Home sleep test
Setting: patient home
Interpreted and supervised by: Victor Nakamura, MD, Diplomate in Sleep Medicine

Findings
Parameter   Value
Total recording time   7.4 hours
Apneas + hypopneas   103
apnea-hypopnea index (AHI)   13.9 /h
SpO2 nadir   78%
Oxygen desaturation index (ODI)   9.5 /h
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an oxygen desaturation
of 4% or more.

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate
- body position
- snore microphone

Positional analysis
Position   Time (min)   Events/h
Supine   192   21.0
Non-supine   170   10.6

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 60 to 101 beats per minute; no sustained arrhythmia. Periodic limb movement
index 10.9 per hour.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
1/1
```

### office_note_100 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0186   02/23/2026 17:18   P.1/2
Riverside Family Medicine
Patient: Blake Kohler   DOB: 1984-06-13   MRN: 1610841
Progress Note
Visit date: 2025-12-21
Provider: Dr. Elena Petrova, MD
Encounter: face-to-face, clinic

SUBJECTIVE
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. 
Medications: vitamin D3 2000 IU daily; fluticasone nasal spray daily; cetirizine 10 mg daily;
atorvastatin 20 mg daily; albuterol inhaler as needed.
Past medical history: Anemia.
Family history: noncontributory.
Social history: occasional alcohol, no tobacco; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Levothyroxine   75 mcg daily   reviewed
Cetirizine   10 mg daily   continue
Albuterol   inhaler as needed   continue
Vitamin   D3 2000 IU daily   continue
Atorvastatin   20 mg daily   continue
1/2
```
Page 2:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0186   02/23/2026 17:18   P.2/2
Riverside Family Medicine
Patient: Blake Kohler   DOB: 1984-06-13   MRN: 1610841
Omeprazole   20 mg daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.

OBJECTIVE
BP 117/71, HR 62, SpO2 96% on room air. BMI 28.4, neck circumference 15 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

ASSESSMENT AND PLAN
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Elena Petrova, MD
2/2
```

### problem_list_100 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0125   02/23/2026 07:20   P.1/1
Riverside Family Medicine
Kohler, Blake  (DOB June 13, 1984)  Acct# 1610841
PROBLEM LIST
Problem   Onset   Status
Anemia   2025   Active
History of stroke (Z86.73)   2018   Active
Obstructive sleep apnea (G47.33)   January 24, 2026   Active
-- Page 1 --
```

### order_100 (order, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Name: KOHLER, Blake | DOB 13-Jun-1984 | MRN 1610841
SLEEP STUDY ORDER
Order date: 22-Dec-2025
Ordering provider: Dr. Elena Petrova, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Elena Petrova, MD
1/1
```

### followup_note_100 (followup_note, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0120   02/12/2026 07:01   P.1/1
Riverside Family Medicine
Patient: Blake Kohler   DOB: 13-Jun-1984   MRN: 1610841
Results Review Visit
Date: 23-Feb-2026
Clinician: Dr. Elena Petrova

Reviewed the home sleep test from 24-Jan-2026: AHI 13.9 events per hour.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed.
Equipment referral to follow.
1/1
```

## cpap_023: profile `p04_conflicting_ahi`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | unclear | ambiguous | conflicting_ahi |
| CPAP-05 | missing | planted | conflicting_ahi |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1982-03-06 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-09-22 | |
| sleep_test_date | found | 2026-10-08 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_ii | |
| sleep_test_channels | found | 7 | |
| respiratory_event_index | conflicting | 10.1, 18.0 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 5.3 | |
| respiratory_event_count | found | 95 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_023 | 2026-10-08 | 1 | `08-Oct-2026` |
| sleep_test_type | sleep_report_023 | hst_type_ii | 1 | `Unattended home sleep apnea test, Type II device (7 channels)` |
| sleep_test_channels | sleep_report_023 | 7 | 1 | `7 channels` |
| test_supervising_physician | sleep_report_023 | Helen Okafor | 1 | `Dr. Helen Okafor` |
| recording_hours | sleep_report_023 | 5.3 | 1 | `318 minutes` |
| respiratory_event_count | sleep_report_023 | 95 | 1 | `95` |
| respiratory_event_index | sleep_report_023 | 18.0 | 1 | `18.0/h` |
| respiratory_event_index_type | sleep_report_023 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_023 | 30.0 | 1 | `>=30% reduction` |
| hypopnea_min_duration_seconds | sleep_report_023 | 10.0 | 1 | `>=10 seconds` |
| hypopnea_desaturation_pct | sleep_report_023 | 4.0 | 1 | `>=4% oxygen desaturation` |
| osa_diagnosis | sleep_report_023 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_023 | 2026-09-22 | 1 | `September 22, 2026` |
| respiratory_event_index | office_note_023 | 10.1 | 2 | `10.1 events/hour` |
| respiratory_event_index_type | office_note_023 | AHI | 2 | `AHI` |
| osa_diagnosis | problem_list_023 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_023 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |

### sleep_report_023 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Patient: Cinthia Bergnaum   DOB: 06-Mar-1982   MRN: 8162800
Sleep Study Results
Date of study: 08-Oct-2026
Referring physician: Dr. Grace Lindqvist
Procedure: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep
medicine)

Summary of results
Parameter   Value
Total recording time   318 minutes
Apneas + hypopneas   95
apnea-hypopnea index (AHI)   18.0/h
SpO2 nadir   84%
Oxygen desaturation index (ODI)   10.6 /h
Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal
movement lasting >=10 seconds with >=4% oxygen desaturation.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
1/1
```

### office_note_023 (office_note, text_layer, 2 page(s))

Page 1:

```text
Northgate Primary Care
Bergnaum, Cinthia  (DOB March 6, 1982)  Acct# 8162800
Outpatient Clinic Visit
Date of service: September 22, 2026
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed
partner reports loud snoring and witnessed pauses in breathing. 
Medications: albuterol inhaler as needed; vitamin D3 2000 IU daily; sertraline 50 mg daily;
atorvastatin 20 mg daily; levothyroxine 75 mcg daily.
Past medical history: Adolescent idiopathic scoliosis, Chronic sinusitis, Dependent drug
abuse, Impacted molars.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a truck driver.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Vitamin   D3 2000 IU daily   reviewed
Sertraline   50 mg daily   continue
Omeprazole   20 mg daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.
1/2
```
Page 2:

```text
Northgate Primary Care
Bergnaum, Cinthia  (DOB March 6, 1982)  Acct# 8162800

Exam:
BP 126/71, HR 65, SpO2 98% on room air. BMI 32.8, neck circumference 16 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Addendum (October 15, 2026): reviewed this patient's sleep study; AHI 10.1 events/hour.
Electronically signed by Dr. Grace Lindqvist, MD
2/2
```

### problem_list_023 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Bergnaum, Cinthia  (DOB March 6, 1982)  Acct# 8162800
PROBLEM LIST
- Adolescent idiopathic scoliosis (onset 2015)
- Chronic sinusitis (onset 2020)
- Dependent drug abuse (onset 2011)
- Impacted molars (onset 2022)
- Obstructive sleep apnea (G47.33), added October 8, 2026
1/1
```

### order_023 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: BERGNAUM, Cinthia | DOB 1982-03-06 | MRN 8162800
Diagnostic Sleep Study Requisition
Order date: 2026-09-23
Ordering provider: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Grace Lindqvist, MD
-- Page 1 --
```

## cpap_132: profile `p05_family_history`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | missing | planted | family_history |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1976-01-26 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-02-15 | |
| sleep_test_date | found | 2026-03-09 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_iv | |
| sleep_test_channels | found | 3 | |
| respiratory_event_index | found | 7.3 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.0 | |
| respiratory_event_count | found | 51 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | found | history of stroke\|family, hypertension\|family | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_132 | 2026-03-09 | 1 | `03/09/2026` |
| sleep_test_type | sleep_report_132 | hst_type_iv | 1 | `Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` |
| sleep_test_channels | sleep_report_132 | 3 | 1 | `3 channels` |
| test_supervising_physician | sleep_report_132 | Helen Okafor | 1 | `Dr. Helen Okafor` |
| recording_hours | sleep_report_132 | 7.0 | 1 | `Total recording time: 7.0 hours` |
| respiratory_event_count | sleep_report_132 | 51 | 1 | `Total apneas + hypopneas: 51` |
| respiratory_event_index | sleep_report_132 | 7.3 | 1 | `7.3 events/hour` |
| respiratory_event_index_type | sleep_report_132 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_132 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_132 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_132 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_132 | present | 1 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_132 | 2026-02-15 | 1 | `February 15, 2026` |
| comorbid_conditions | office_note_132 | hypertension (family) | 1 | `hypertension in the father` |
| comorbid_conditions | office_note_132 | history of stroke (family) | 1 | `a stroke in the mother` |
| osa_diagnosis | problem_list_132 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_132 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |

### sleep_report_132 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Summit Sleep Laboratory
Patient: Lang Brown   DOB: 01/26/1976   MRN: 1007709
Sleep Diagnostic Report
Study date: 03/09/2026
Referring physician: Dr. Grace Lindqvist
Test performed: Unattended home sleep apnea test, Type IV device recording 3 channels
(airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate

Positional analysis
Position   Time (min)   Events/h
Supine   193   11.7
Non-supine   242   5.1

Technician notes
Brief nasal cannula displacement corrected by the patient; remainder of the recording
technically adequate.
Heart rate ranged from 51 to 90 beats per minute; no sustained arrhythmia. Periodic
limb movement index 4.6 per hour.

Summary of results
Total recording time: 7.0 hours
Total apneas + hypopneas: 51
AHI: 7.3 events/hour
Oxygen saturation nadir: 85%
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with
an oxygen desaturation of 4% or more.

Impression: Mild obstructive sleep apnea.
Electronically signed: Dr. Helen Okafor, MD
Page 1 of 1
```

### office_note_132 (office_note, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Patient: Lang Brown   DOB: January 26, 1976   MRN: 1007709
Progress Note
Visit date: February 15, 2026
Provider: Dr. Grace Lindqvist, MD
Encounter: face-to-face, clinic

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed
partner reports loud snoring and witnessed pauses in breathing. 
Medications: vitamin D3 2000 IU daily; atorvastatin 20 mg daily; fluticasone nasal
spray daily; albuterol inhaler as needed; sertraline 50 mg daily.
Past medical history: Anemia, Chronic sinusitis, Idiopathic atrophic hypothyroidism.
Family history is notable for hypertension in the father and a stroke in the mother
at 70.
Social history: never smoker; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Cetirizine   10 mg daily   continue
Sertraline   50 mg daily   continue
Vitamin   D3 2000 IU daily   continue
Fluticasone   nasal spray daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 117/79, HR 69, SpO2 95% on room air. BMI 35.1, neck circumference 15 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Grace Lindqvist, MD
1/1
```

### problem_list_132 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Riverside Family Medicine   TEL (555) 0189   03/31/2026 15:29   P.1/1
Riverside Family Medicine
Name: BROWN, Lang | DOB 01/26/1976 | MRN 1007709
PROBLEM LIST
- Anemia (onset 2023)
- Chronic sinusitis (onset 2021)
- Idiopathic atrophic hypothyroidism (onset 2014)
- Obstructive sleep apnea (G47.33), added 03/09/2026
1/1
```

### order_132 (order, text_layer, 1 page(s))

Page 1:

```text
Riverside Family Medicine
Brown, Lang  (DOB January 26, 1976)  Acct# 1007709
Order: Sleep Testing
Order date: February 17, 2026
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Grace Lindqvist, MD
1/1
```

## cpap_095: profile `p05_negation`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | missing | planted | negation |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1980-05-26 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2025-12-11 | |
| sleep_test_date | found | 2026-01-15 | |
| test_ordering_physician | found | Grace Lindqvist | |
| test_supervising_physician | found | Victor Nakamura | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 6.0 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 4.5 | |
| respiratory_event_count | found | 27 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | found | excessive daytime sleepiness\|negated, impaired cognition\|negated, insomnia\|negated, mood disorders\|negated | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_095 | 2026-01-15 | 1 | `15-Jan-2026` |
| sleep_test_type | sleep_report_095 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_095 | Victor Nakamura | 1 | `Victor Nakamura` |
| recording_hours | sleep_report_095 | 4.5 | 1 | `Total sleep time was 4.5 hours` |
| respiratory_event_count | sleep_report_095 | 27 | 1 | `27 apneas and hypopneas` |
| respiratory_event_index | sleep_report_095 | 6.0 | 1 | `6.0 events/hour` |
| respiratory_event_index_type | sleep_report_095 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_095 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_095 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_095 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_095 | present | 2 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_095 | 2025-12-11 | 1 | `December 11, 2025` |
| sleep_symptoms | office_note_095 | excessive daytime sleepiness (negated) | 1 | `Specifically denies daytime sleepiness, insomnia, cognitive complaints or depressed mood.` |
| sleep_symptoms | office_note_095 | impaired cognition (negated) | 1 | `Specifically denies daytime sleepiness, insomnia, cognitive complaints or depressed mood.` |
| sleep_symptoms | office_note_095 | mood disorders (negated) | 1 | `Specifically denies daytime sleepiness, insomnia, cognitive complaints or depressed mood.` |
| sleep_symptoms | office_note_095 | insomnia (negated) | 1 | `Specifically denies daytime sleepiness, insomnia, cognitive complaints or depressed mood.` |
| osa_diagnosis | problem_list_095 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_095 | Grace Lindqvist | 1 | `Dr. Grace Lindqvist` |

### sleep_report_095 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Summit Sleep Laboratory
Name: CHAMPLIN, Ivelisse | DOB 26-May-1980 | MRN 7382283
SLEEP STUDY REPORT
Study date: 15-Jan-2026
Referring physician: Dr. Grace Lindqvist
Test performed: Attended in-laboratory polysomnography (PSG)
Setting: Summit Sleep Laboratory
Interpreted and supervised by: Victor Nakamura, MD, Diplomate in Sleep Medicine

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts

Sleep architecture
Stage   Percent of sleep
N1   10%
N2   47%
N3   20%
REM   23%
Sleep efficiency 81%; sleep latency 25 minutes; REM latency 100 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   164   8.1
Non-supine   192   2.5

Technician notes
Brief nasal cannula displacement corrected by the patient; remainder of the recording technically
adequate.
Heart rate ranged from 54 to 104 beats per minute; no sustained arrhythmia. Periodic limb movement
index 1.7 per hour.

Summary of results
Total sleep time was 4.5 hours, during which 27 apneas and hypopneas were recorded, giving an
apnea-hypopnea index (AHI) of 6.0 events/hour. The oxygen saturation nadir was 89%.
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an oxygen desaturation
of 4% or more.

1/2
```
Page 2:

```text
Summit Sleep Laboratory
Name: CHAMPLIN, Ivelisse | DOB 26-May-1980 | MRN 7382283
Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
2/2
```

### office_note_095 (office_note, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0195   02/04/2026 10:47   P.1/2
Northgate Primary Care
Champlin, Ivelisse  (DOB May 26, 1980)  Acct# 7382283
Outpatient Clinic Visit
Date of service: December 11, 2025
Provider: Dr. Grace Lindqvist, MD
Encounter: face-to-face, clinic

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed
partner reports loud snoring and witnessed pauses in breathing. Specifically denies
daytime sleepiness, insomnia, cognitive complaints or depressed mood. 

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Levothyroxine   75 mcg daily   continue
Fluticasone   nasal spray daily   continue
Vitamin   D3 2000 IU daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.
Medications: cetirizine 10 mg daily; levothyroxine 75 mcg daily; metformin 500 mg twice
daily; omeprazole 20 mg daily.
Past medical history: Anemia.
Family history: noncontributory.
-- Page 1 --
```
Page 2:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0195   02/04/2026 10:47   P.2/2
Northgate Primary Care
Champlin, Ivelisse  (DOB May 26, 1980)  Acct# 7382283
Social history: occasional alcohol, no tobacco; works as an accountant.

Exam:
BP 123/80, HR 73, SpO2 99% on room air. BMI 32.1, neck circumference 16 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Grace Lindqvist, MD
-- Page 2 --
```

### problem_list_095 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: CHAMPLIN, Ivelisse | DOB 1980-05-26 | MRN 7382283
PROBLEM LIST
Problem   Onset   Status
Anemia   2019   Active
Obstructive sleep apnea (G47.33)   2026-01-15   Active
1/1
```

### order_095 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Ivelisse Champlin   DOB: 1980-05-26   MRN: 7382283
Diagnostic Sleep Study Requisition
Order date: 2025-12-11
Ordering provider: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine
1/1
```

## cpap_006: profile `p05_no_support`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1985-03-04 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-03-28 | |
| sleep_test_date | found | 2026-04-30 | |
| test_ordering_physician | found | Owen Castellano | |
| test_supervising_physician | found | Ruth Abernathy | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 14.0 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.9 | |
| respiratory_event_count | found | 97 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_006 | 2026-04-30 | 1 | `04/30/2026` |
| sleep_test_type | sleep_report_006 | hst_type_iii | 1 | `Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` |
| sleep_test_channels | sleep_report_006 | 4 | 1 | `4 channels` |
| test_supervising_physician | sleep_report_006 | Ruth Abernathy | 1 | `Dr. Ruth Abernathy` |
| recording_hours | sleep_report_006 | 6.9 | 1 | `Total recording time: 6.9 hours` |
| respiratory_event_count | sleep_report_006 | 97 | 1 | `Total apneas + hypopneas: 97` |
| respiratory_event_index | sleep_report_006 | 14.0 | 1 | `14.0 /hr` |
| respiratory_event_index_type | sleep_report_006 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_006 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_006 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_006 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_006 | present | 2 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_006 | 2026-03-28 | 1 | `2026-03-28` |
| osa_diagnosis | problem_list_006 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_006 | Owen Castellano | 1 | `Dr. Owen Castellano` |

### sleep_report_006 (sleep_report, text_layer, 2 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Name: DAVIS, Tristan | DOB 03/04/1985 | MRN 6802469
SLEEP STUDY REPORT
Recording date: 04/30/2026
Referring physician: Dr. Owen Castellano
Test performed: Unattended home sleep apnea test, Type III device (4 channels: nasal
airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreted and supervised by: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.9 hours
Total apneas + hypopneas: 97
AHI: 14.0 /hr
Oxygen saturation nadir: 78%
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an
oxygen desaturation of 4% or more.

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate

Positional analysis
Position   Time (min)   Events/h
Supine   163   22.8
Non-supine   236   4.9

Technician notes
Brief nasal cannula displacement corrected by the patient; remainder of the recording
technically adequate.
Heart rate ranged from 59 to 96 beats per minute; no sustained arrhythmia. Periodic limb
movement index 2.8 per hour.

Page 1 of 2
```
Page 2:

```text
Lakeshore Sleep Disorders Center
Name: DAVIS, Tristan | DOB 03/04/1985 | MRN 6802469
Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
Page 2 of 2
```

### office_note_006 (office_note, text_layer, 2 page(s))

Page 1:

```text
Northgate Primary Care
Davis, Tristan  (DOB 1985-03-04)  Acct# 6802469
Progress Note
DOS: 2026-03-28
Provider: Dr. Owen Castellano, MD
Encounter: face-to-face, clinic

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: atorvastatin 20 mg daily; levothyroxine 75 mcg daily; albuterol inhaler as needed; fluticasone
nasal spray daily.
Past medical history: Chronic kidney disease stage 1, Chronic sinusitis, Disorder of kidney due to diabetes
mellitus.
Family history: noncontributory.
Social history: never smoker; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Fluticasone   nasal spray daily   reviewed
Omeprazole   20 mg daily   reviewed
Cetirizine   10 mg daily   reviewed
Sertraline   50 mg daily   reviewed
Vitamin   D3 2000 IU daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 118/70, HR 80, SpO2 98% on room air. BMI 29.8, neck circumference 17 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
-- Page 1 --
```
Page 2:

```text
Northgate Primary Care
Davis, Tristan  (DOB 1985-03-04)  Acct# 6802469
Electronically signed by Dr. Owen Castellano, MD
-- Page 2 --
```

### problem_list_006 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0194   05/10/2026 16:31   P.1/1
Northgate Primary Care
Davis, Tristan  (DOB 03/04/1985)  Acct# 6802469
Active Problems
Problem   Onset   Status
Chronic kidney disease stage 1   2019   Active
Chronic sinusitis   2016   Active
Disorder of kidney due to diabetes mellitus   2019   Active
Obstructive sleep apnea (G47.33)   04/30/2026   Active
-- Page 1 --
```

### order_006 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Tristan Davis   DOB: March 4, 1985   MRN: 6802469
Diagnostic Sleep Study Requisition
Order date: March 28, 2026
Ordered by: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
-- Page 1 --
```

## cpap_017: profile `p06_ambiguous`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | unclear | ambiguous |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1954-05-18 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-09-07 | |
| sleep_test_date | found | 2026-10-08 | |
| test_ordering_physician | found | Rahul Mehra | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 46.1 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | unusable |  | |
| respiratory_event_count | found | 254 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_017 | 2026-10-08 | 1 | `October 8, 2026` |
| sleep_test_type | sleep_report_017 | hst_type_iii | 1 | `Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` |
| sleep_test_channels | sleep_report_017 | 4 | 1 | `4 channels` |
| test_supervising_physician | sleep_report_017 | Helen Okafor | 1 | `Helen Okafor` |
| recording_hours | sleep_report_017 | (mentioned, no usable value) | 1 | `Total recording time is documented in the technician log (not in this summary).` |
| respiratory_event_count | sleep_report_017 | 254 | 1 | `254 apneas and hypopneas` |
| respiratory_event_index | sleep_report_017 | 46.1 | 1 | `46.1 /hr` |
| respiratory_event_index_type | sleep_report_017 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_017 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_017 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_017 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_017 | present | 1 | `obstructive sleep apnea` |
| evaluation_visit_date | office_note_017 | 2026-09-07 | 1 | `September 7, 2026` |
| osa_diagnosis | problem_list_017 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_017 | Rahul Mehra | 1 | `Dr. Rahul Mehra` |

### sleep_report_017 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Summit Sleep Laboratory   TEL (555) 0112   11/07/2026 07:15   P.1/1
Summit Sleep Laboratory
Patient: Queenie Hagenes   DOB: May 18, 1954   MRN: 2190390
Sleep Diagnostic Report
Study date: October 8, 2026
Referring physician: Dr. Rahul Mehra
Procedure: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory
effort, heart rate, SpO2)
Setting: patient home
Interpreted and supervised by: Helen Okafor, MD, Diplomate in Sleep Medicine

RESULTS
Total recording time is documented in the technician log (not in this summary).
A total of 254 apneas and hypopneas were recorded, giving an apnea-hypopnea index (AHI) of 46.1 /hr.
The oxygen saturation nadir was 80%.
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an oxygen desaturation
of 4% or more.

Impression: Severe obstructive sleep apnea.
Electronically signed: Dr. Helen Okafor, MD
Page 1 of 1
```

### office_note_017 (office_note, text_layer, 2 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Queenie Hagenes   DOB: May 18, 1954   MRN: 2190390
Progress Note
Visit date: September 7, 2026
Provider: Dr. Rahul Mehra, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: vitamin D3 2000 IU daily; levothyroxine 75 mcg daily; sertraline 50 mg daily; metformin
500 mg twice daily.
Past medical history: none significant.
Family history: noncontributory.
Social history: never smoker; works as a nurse.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Vitamin   D3 2000 IU daily   continue
Fluticasone   nasal spray daily   continue
Cetirizine   10 mg daily   continue
Metformin   500 mg twice daily   continue
Sertraline   50 mg daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

Exam:
BP 115/80, HR 86, SpO2 96% on room air. BMI 39.8, neck circumference 17 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.
-- Page 1 --
```
Page 2:

```text
Northgate Primary Care
Patient: Queenie Hagenes   DOB: May 18, 1954   MRN: 2190390

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Rahul Mehra, MD
-- Page 2 --
```

### problem_list_017 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Patient: Queenie Hagenes   DOB: 1954-05-18   MRN: 2190390
Active Problems
Problem   Onset   Status
Obstructive sleep apnea (G47.33)   2026-10-08   Active
Page 1 of 1
```

### order_017 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Northgate Primary Care   TEL (555) 0191   11/06/2026 11:23   P.1/1
Northgate Primary Care
Hagenes, Queenie  (DOB 1954-05-18)  Acct# 2190390
SLEEP STUDY ORDER
Order date: 2026-09-09
Ordering provider: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine
Page 1 of 1
```

## cpap_037: profile `p06_short_fail`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | missing | planted |  |
| CPAP-07 | met | planted |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1983-08-10 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-03-15 | |
| sleep_test_date | found | 2026-04-12 | |
| test_ordering_physician | found | Owen Castellano | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 21.5 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 1.3 | |
| respiratory_event_count | found | 28 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 4.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_037 | 2026-04-12 | 1 | `04/12/2026` |
| sleep_test_type | sleep_report_037 | hst_type_iii | 1 | `Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` |
| sleep_test_channels | sleep_report_037 | 4 | 1 | `4 channels` |
| test_supervising_physician | sleep_report_037 | Helen Okafor | 1 | `Dr. Helen Okafor` |
| recording_hours | sleep_report_037 | 1.3 | 1 | `1.3 h` |
| respiratory_event_count | sleep_report_037 | 28 | 1 | `28` |
| respiratory_event_index | sleep_report_037 | 21.5 | 1 | `21.5 /hr` |
| respiratory_event_index_type | sleep_report_037 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_037 | 30.0 | 1 | `at least 30% drop` |
| hypopnea_min_duration_seconds | sleep_report_037 | 10.0 | 1 | `at least 10 seconds` |
| hypopnea_desaturation_pct | sleep_report_037 | 4.0 | 1 | `desaturation of 4% or more` |
| osa_diagnosis | sleep_report_037 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_037 | 2026-03-15 | 1 | `03/15/2026` |
| osa_diagnosis | problem_list_037 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_037 | Owen Castellano | 1 | `Dr. Owen Castellano` |
| sleep_test_date | followup_note_037 | 2026-04-12 | 1 | `2026-04-12` |
| respiratory_event_index | followup_note_037 | 21.5 | 1 | `21.5 events per hour` |
| respiratory_event_index_type | followup_note_037 | AHI | 1 | `AHI` |
| osa_diagnosis | followup_note_037 | present | 1 | `obstructive sleep apnea` |

### sleep_report_037 (sleep_report, scanned, 2 page(s))

Page 1:

```text
FAX FROM: Lakeshore Sleep Disorders Center   TEL (555) 0116   04/27/2026 15:23   P.1/2
Lakeshore Sleep Disorders Center
Name: TORP, Elmo | DOB 08/10/1983 | MRN 6736288
Sleep Diagnostic Report
Recording date: 04/12/2026
Referring physician: Dr. Owen Castellano
Procedure: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory
effort, heart rate, SpO2)
Setting: patient home
Interpreted and supervised by: Dr. Helen Okafor, MD

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)
- heart rate
- body position
- snore microphone

Positional analysis
Position   Time (min)   Events/h
Supine   190   34.0
Non-supine   145   13.5

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 53 to 107 beats per minute; no sustained arrhythmia. Periodic limb movement
index 3.2 per hour.

Findings
Parameter   Value
Total recording time   1.3 h
Apneas + hypopneas   28
apnea-hypopnea index (AHI)   21.5 /hr
SpO2 nadir   87%
Oxygen desaturation index (ODI)   18.7 /h
Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, with an oxygen desaturation
of 4% or more.

Impression: Obstructive sleep apnea, moderate (G47.33).
Page 1 of 2
```
Page 2:

```text
FAX FROM: Lakeshore Sleep Disorders Center   TEL (555) 0116   04/27/2026 15:23   P.2/2
Lakeshore Sleep Disorders Center
Name: TORP, Elmo | DOB 08/10/1983 | MRN 6736288
Electronically signed: Dr. Helen Okafor, MD
Page 2 of 2
```

### office_note_037 (office_note, text_layer, 2 page(s))

Page 1:

```text
Northgate Primary Care
Torp, Elmo  (DOB 08/10/1983)  Acct# 6736288
Outpatient Clinic Visit
Visit date: 03/15/2026
Provider: Dr. Owen Castellano, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. 

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Fluticasone   nasal spray daily   continue
Cetirizine   10 mg daily   reviewed
Omeprazole   20 mg daily   reviewed
Albuterol   inhaler as needed   continue
Atorvastatin   20 mg daily   reviewed
Metformin   500 mg twice daily   continue
Counseled on weight management, positional therapy and avoiding alcohol and sedatives
near bedtime. Drowsy-driving precautions reviewed. Questions answered.
Medications: vitamin D3 2000 IU daily; atorvastatin 20 mg daily; metformin 500 mg twice
daily.
Past medical history: none significant.
1/2
```
Page 2:

```text
Northgate Primary Care
Torp, Elmo  (DOB 08/10/1983)  Acct# 6736288
Family history: noncontributory.
Social history: occasional alcohol, no tobacco; works as a teacher.

Exam:
BP 126/77, HR 83, SpO2 99% on room air. BMI 38.1, neck circumference 16 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Owen Castellano, MD
2/2
```

### problem_list_037 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Torp, Elmo  (DOB August 10, 1983)  Acct# 6736288
PROBLEM LIST
Problem   Onset   Status
Obstructive sleep apnea (G47.33)   April 12, 2026   Active
1/1
```

### order_037 (order, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: TORP, Elmo | DOB August 10, 1983 | MRN 6736288
Diagnostic Sleep Study Requisition
Order date: March 16, 2026
Ordered by: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Owen Castellano, MD
-- Page 1 --
```

### followup_note_037 (followup_note, text_layer, 1 page(s))

Page 1:

```text
Northgate Primary Care
Name: TORP, Elmo | DOB 1983-08-10 | MRN 6736288
Telephone Encounter
Date: 2026-05-05
Clinician: Dr. Helen Okafor

Called patient to review the home sleep test from 2026-04-12: AHI 21.5 events per hour.
Assessment: obstructive sleep apnea.
Plan: discussed positive airway pressure therapy; patient agrees to proceed. Equipment
referral to follow.
1/1
```

## cpap_110: profile `p07_3pct`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | missing | planted | hypopnea_3pct |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1991-09-03 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-05-21 | |
| sleep_test_date | found | 2026-05-31 | |
| test_ordering_physician | found | Marcus Oyelaran | |
| test_supervising_physician | found | Helen Okafor | |
| sleep_test_type | found | hst_type_iii | |
| sleep_test_channels | found | 4 | |
| respiratory_event_index | found | 25.1 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.3 | |
| respiratory_event_count | found | 183 | |
| hypopnea_airflow_reduction_pct | found | 30.0 | |
| hypopnea_min_duration_seconds | found | 10.0 | |
| hypopnea_desaturation_pct | found | 3.0 | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_110 | 2026-05-31 | 1 | `31-May-2026` |
| sleep_test_type | sleep_report_110 | hst_type_iii | 1 | `Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` |
| sleep_test_channels | sleep_report_110 | 4 | 1 | `4 channels` |
| test_supervising_physician | sleep_report_110 | Helen Okafor | 1 | `Helen Okafor` |
| recording_hours | sleep_report_110 | 7.3 | 1 | `Total recording time was 7.3 hours` |
| respiratory_event_count | sleep_report_110 | 183 | 1 | `183 apneas and hypopneas` |
| respiratory_event_index | sleep_report_110 | 25.1 | 1 | `25.1 /hr` |
| respiratory_event_index_type | sleep_report_110 | AHI | 1 | `apnea-hypopnea index (AHI)` |
| hypopnea_airflow_reduction_pct | sleep_report_110 | 30.0 | 1 | `30% or greater airflow reduction` |
| hypopnea_min_duration_seconds | sleep_report_110 | 10.0 | 1 | `10 seconds or longer` |
| hypopnea_desaturation_pct | sleep_report_110 | 3.0 | 1 | `3% desaturation` |
| osa_diagnosis | sleep_report_110 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_110 | 2026-05-21 | 1 | `21-May-2026` |
| osa_diagnosis | problem_list_110 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_110 | Marcus Oyelaran | 1 | `Dr. Marcus Oyelaran` |

### sleep_report_110 (sleep_report, text_layer, 1 page(s))

Page 1:

```text
Lakeshore Sleep Disorders Center
Patient: Brooks Hilpert   DOB: 03-Sep-1991   MRN: 9145217
Sleep Study Results
Study date: 31-May-2026
Referring physician: Dr. Marcus Oyelaran
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory
effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Helen Okafor, MD, Diplomate in Sleep Medicine

Recording montage
- nasal pressure
- oronasal thermistor
- thoracic effort belt
- abdominal effort belt
- pulse oximetry (SpO2)

Positional analysis
Position   Time (min)   Events/h
Supine   88   30.3
Non-supine   101   14.5

Technician notes
Study started and ended without interruption. Signal quality adequate on all channels. Patient reported a
typical night of sleep.
Heart rate ranged from 60 to 88 beats per minute; no sustained arrhythmia. Periodic limb movement index
0.4 per hour.

Summary of results
Total recording time was 7.3 hours, during which 183 apneas and hypopneas were recorded, giving an
apnea-hypopnea index (AHI) of 25.1 /hr. The oxygen saturation nadir was 81%.
Hypopnea rule: 30% or greater airflow reduction for 10 seconds or longer, associated with a 3%
desaturation or an arousal.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
1/1
```

### office_note_110 (office_note, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: HILPERT, Brooks | DOB 03-Sep-1991 | MRN 9145217
Progress Note
Date of service: 21-May-2026
Provider: Dr. Marcus Oyelaran, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud snoring and
witnessed pauses in breathing. 
Medications: albuterol inhaler as needed; vitamin D3 2000 IU daily; cetirizine 10 mg daily; levothyroxine 75
mcg daily.
Past medical history: Chronic kidney disease stage 1, Chronic kidney disease stage 2, Chronic sinusitis,
Disorder of kidney due to diabetes mellitus.
Family history: noncontributory.
Social history: occasional alcohol, no tobacco; works as a contractor.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and leg swelling,
except as noted in the history of present illness.

Exam:
BP 121/71, HR 85, SpO2 99% on room air. BMI 29.0, neck circumference 15 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Marcus Oyelaran, MD
Page 1 of 1
```

### problem_list_110 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Hilpert, Brooks  (DOB 09/03/1991)  Acct# 9145217
Problem List (EHR export)
Problem   Onset   Status
Chronic kidney disease stage 1   2013   Active
Chronic kidney disease stage 2   2016   Active
Chronic sinusitis   2018   Active
Disorder of kidney due to diabetes mellitus   2023   Active
Microalbuminuria due to type 2 diabetes mellitus   2025   Active
Obstructive sleep apnea (G47.33)   05/31/2026   Active
-- Page 1 --
```

### order_110 (order, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Patient: Brooks Hilpert   DOB: 09/03/1991   MRN: 9145217
SLEEP STUDY ORDER
Order date: 05/21/2026
Ordering provider: Dr. Marcus Oyelaran, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
1/1
```

## cpap_056: profile `p07_absent`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | missing | planted |  |
| CPAP-05 | met | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | missing | absent |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1960-07-09 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-02-17 | |
| sleep_test_date | found | 2026-03-14 | |
| test_ordering_physician | found | Dana Whitfield | |
| test_supervising_physician | found | Victor Nakamura | |
| sleep_test_type | found | attended_psg_lab | |
| sleep_test_channels | not_found |  | |
| respiratory_event_index | found | 11.4 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 6.3 | |
| respiratory_event_count | found | 72 | |
| hypopnea_airflow_reduction_pct | not_found |  | |
| hypopnea_min_duration_seconds | not_found |  | |
| hypopnea_desaturation_pct | not_found |  | |
| sleep_symptoms | found | excessive daytime sleepiness\|present | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_056 | 2026-03-14 | 1 | `03/14/2026` |
| sleep_test_type | sleep_report_056 | attended_psg_lab | 1 | `Attended in-laboratory polysomnography (PSG)` |
| test_supervising_physician | sleep_report_056 | Victor Nakamura | 1 | `Dr. Victor Nakamura` |
| recording_hours | sleep_report_056 | 6.3 | 1 | `Total sleep time: 6.3 hours` |
| respiratory_event_count | sleep_report_056 | 72 | 1 | `Total apneas + hypopneas: 72` |
| respiratory_event_index | sleep_report_056 | 11.4 | 1 | `11.4 /hr` |
| respiratory_event_index_type | sleep_report_056 | AHI | 1 | `AHI` |
| osa_diagnosis | sleep_report_056 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_056 | 2026-02-17 | 1 | `02/17/2026` |
| sleep_symptoms | office_note_056 | excessive daytime sleepiness (present) | 1 | `Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 17.` |
| osa_diagnosis | problem_list_056 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_056 | Dana Whitfield | 1 | `Dr. Dana Whitfield` |

### sleep_report_056 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Lakeshore Sleep Disorders Center   TEL (555) 0171   03/29/2026 10:45   P.1/1
Lakeshore Sleep Disorders Center
Name: GLOVER, Lona | DOB 07/09/1960 | MRN 3787046
Sleep Diagnostic Report
Recording date: 03/14/2026
Referring physician: Dr. Dana Whitfield
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified,
sleep medicine)

Recording montage
- EEG (F4-M1, C4-M1, O2-M1)
- left and right EOG
- chin EMG
- ECG
- nasal pressure and oronasal thermistor
- thoracic and abdominal RIP belts
- pulse oximetry (SpO2)
- leg EMG
- body position
- snore sensor

Sleep architecture
Stage   Percent of sleep
N1   14%
N2   60%
N3   14%
REM   12%
Sleep efficiency 82%; sleep latency 39 minutes; REM latency 106 minutes.

Positional analysis
Position   Time (min)   Events/h
Supine   188   18.1
Non-supine   203   8.7

Technician notes
Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.
Heart rate ranged from 49 to 105 beats per minute; no sustained arrhythmia. Periodic
limb movement index 10.2 per hour.

Summary of results
Total sleep time: 6.3 hours
Total apneas + hypopneas: 72
AHI: 11.4 /hr
Oxygen saturation nadir: 85%

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
1/1
```

### office_note_056 (office_note, text_layer, 2 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: GLOVER, Lona | DOB 07/09/1960 | MRN 3787046
OFFICE VISIT NOTE
Visit date: 02/17/2026
Provider: Dr. Dana Whitfield, MD
Visit type: in-person office visit

SUBJECTIVE
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. Reports excessive daytime sleepiness; Epworth Sleepiness
Scale score 17. 
Medications: levothyroxine 75 mcg daily; metformin 500 mg twice daily.
Past medical history: Anemia, Dependent drug abuse, Loss of teeth, Metabolic syndrome X.
Family history: noncontributory.
Social history: former smoker, quit 2015; works as a teacher.

Review of systems
Constitutional: no fever, chills or unintended weight change.
Eyes: no vision changes.
ENT: nasal congestion at night; no sore throat.
Cardiovascular: no chest pain, palpitations or leg swelling.
Respiratory: no cough or wheezing; snoring as above.
Gastrointestinal: occasional heartburn; no abdominal pain.
Genitourinary: nocturia once or twice nightly.
Musculoskeletal: mild low back stiffness.
Skin: no rashes.
Neurological: morning headaches some days; no weakness.
Endocrine: no heat or cold intolerance.

Medication reconciliation
Medication   Dose   Status
Cetirizine   10 mg daily   continue
Albuterol   inhaler as needed   continue
Vitamin   D3 2000 IU daily   continue
Omeprazole   20 mg daily   continue
Sertraline   50 mg daily   continue
Levothyroxine   75 mcg daily   reviewed
Counseled on weight management, positional therapy and avoiding alcohol and sedatives near bedtime.
Drowsy-driving precautions reviewed. Questions answered.

OBJECTIVE
BP 112/78, HR 76, SpO2 95% on room air. BMI 30.7, neck circumference 18 in, Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

ASSESSMENT AND PLAN
Suspected obstructive sleep apnea. Sleep study ordered.
Page 1 of 2
```
Page 2:

```text
Harbor View Internal Medicine
Name: GLOVER, Lona | DOB 07/09/1960 | MRN 3787046
Electronically signed by Dr. Dana Whitfield, MD
Page 2 of 2
```

### problem_list_056 (problem_list, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0153   04/19/2026 16:04   P.1/1
Harbor View Internal Medicine
Glover, Lona  (DOB 1960-07-09)  Acct# 3787046
Problem List (EHR export)
- Anemia (onset 2014)
- Dependent drug abuse (onset 2015)
- Loss of teeth (onset 2010)
- Metabolic syndrome X (onset 2023)
- Obstructive sleep apnea (G47.33), added 2026-03-14
Page 1 of 1
```

### order_056 (order, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Patient: Lona Glover   DOB: 09-Jul-1960   MRN: 3787046
Order: Sleep Testing
Order date: 18-Feb-2026
Ordering provider: Dr. Dana Whitfield, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: home sleep apnea test or in-lab polysomnography per sleep medicine
Priority: routine; schedule within 30 days
1/1
```

## cpap_066: profile `p07_vague`, expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases |
|---|---|---|---|
| CPAP-00 | met | planted |  |
| CPAP-01 | met | planted |  |
| CPAP-02 | met | planted |  |
| CPAP-03 | met | planted |  |
| CPAP-04 | met | planted |  |
| CPAP-05 | missing | planted |  |
| CPAP-06 | met | planted |  |
| CPAP-07 | unclear | ambiguous |  |

| Field | Status | Values | Label OK? |
|---|---|---|---|
| birth_date | found | 1955-11-23 | |
| osa_diagnosis | found | present | |
| evaluation_visit_date | found | 2026-09-08 | |
| sleep_test_date | found | 2026-10-11 | |
| test_ordering_physician | found | Elena Petrova | |
| test_supervising_physician | found | Victor Nakamura | |
| sleep_test_type | found | hst_type_iv | |
| sleep_test_channels | found | 3 | |
| respiratory_event_index | found | 25.3 | |
| respiratory_event_index_type | found | AHI | |
| recording_hours | found | 7.4 | |
| respiratory_event_count | found | 187 | |
| hypopnea_airflow_reduction_pct | unusable |  | |
| hypopnea_min_duration_seconds | unusable |  | |
| hypopnea_desaturation_pct | unusable |  | |
| sleep_symptoms | not_found |  | |
| comorbid_conditions | not_found |  | |

| Field | Document | Value | Page | Quote |
|---|---|---|---|---|
| sleep_test_date | sleep_report_066 | 2026-10-11 | 1 | `2026-10-11` |
| sleep_test_type | sleep_report_066 | hst_type_iv | 1 | `Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` |
| sleep_test_channels | sleep_report_066 | 3 | 1 | `3 channels` |
| test_supervising_physician | sleep_report_066 | Victor Nakamura | 1 | `Dr. Victor Nakamura` |
| recording_hours | sleep_report_066 | 7.4 | 1 | `Total recording time: 444 minutes` |
| respiratory_event_count | sleep_report_066 | 187 | 1 | `Total apneas + hypopneas: 187` |
| respiratory_event_index | sleep_report_066 | 25.3 | 1 | `25.3/h` |
| respiratory_event_index_type | sleep_report_066 | AHI | 1 | `AHI` |
| hypopnea_airflow_reduction_pct | sleep_report_066 | (mentioned, no usable value) | 1 | `Scoring: events were scored according to the current AASM Scoring Manual.` |
| hypopnea_min_duration_seconds | sleep_report_066 | (mentioned, no usable value) | 1 | `Scoring: events were scored according to the current AASM Scoring Manual.` |
| hypopnea_desaturation_pct | sleep_report_066 | (mentioned, no usable value) | 1 | `Scoring: events were scored according to the current AASM Scoring Manual.` |
| osa_diagnosis | sleep_report_066 | present | 1 | `Obstructive sleep apnea` |
| evaluation_visit_date | office_note_066 | 2026-09-08 | 1 | `08-Sep-2026` |
| osa_diagnosis | problem_list_066 | present | 1 | `Obstructive sleep apnea (G47.33)` |
| test_ordering_physician | order_066 | Elena Petrova | 1 | `Dr. Elena Petrova` |

### sleep_report_066 (sleep_report, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Summit Sleep Laboratory   TEL (555) 0198   11/15/2026 16:16   P.1/1
Summit Sleep Laboratory
Name: NIENOW, Britni | DOB 1955-11-23 | MRN 9726986
Sleep Diagnostic Report
Date of study: 2026-10-11
Referring physician: Dr. Elena Petrova
Procedure: Unattended home sleep apnea test, Type IV device recording 3 channels
(airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified,
sleep medicine)

Findings
Total recording time: 444 minutes
Total apneas + hypopneas: 187
AHI: 25.3/h
Oxygen saturation nadir: 90%
ODI (4%): 20.5/h
Scoring: events were scored according to the current AASM Scoring Manual.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
1/1
```

### office_note_066 (office_note, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: NIENOW, Britni | DOB 23-Nov-1955 | MRN 9726986
Progress Note
Visit date: 08-Sep-2026
Provider: Dr. Elena Petrova, MD
Visit type: in-person office visit

History of present illness:
Face-to-face visit to evaluate possible obstructive sleep apnea. Bed partner reports loud
snoring and witnessed pauses in breathing. 
Medications: fluticasone nasal spray daily; omeprazole 20 mg daily; atorvastatin 20 mg
daily.
Past medical history: Anemia, Loss of teeth.
Family history: noncontributory.
Social history: never smoker; works as a nurse.
Review of systems: negative for chest pain, palpitations, fever, weight loss, dysphagia and
leg swelling, except as noted in the history of present illness.

Exam:
BP 121/77, HR 81, SpO2 98% on room air. BMI 28.5, neck circumference 15 in,
Mallampati III.
Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.

Assessment and plan:
Suspected obstructive sleep apnea. Sleep study ordered.
Electronically signed by Dr. Elena Petrova, MD
1/1
```

### problem_list_066 (problem_list, text_layer, 1 page(s))

Page 1:

```text
Harbor View Internal Medicine
Name: NIENOW, Britni | DOB 23-Nov-1955 | MRN 9726986
Active Problems
- Anemia (onset 2021)
- Loss of teeth (onset 2015)
- Obstructive sleep apnea (G47.33), added 11-Oct-2026
-- Page 1 --
```

### order_066 (order, scanned, 1 page(s))

Page 1:

```text
FAX FROM: Harbor View Internal Medicine   TEL (555) 0122   11/08/2026 09:01   P.1/1
Harbor View Internal Medicine
Name: NIENOW, Britni | DOB November 23, 1955 | MRN 9726986
Diagnostic Sleep Study Requisition
Order date: September 8, 2026
Ordered by: Dr. Elena Petrova, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
Priority: routine; schedule within 30 days
Signature: /s/ Dr. Elena Petrova, MD
1/1
```
