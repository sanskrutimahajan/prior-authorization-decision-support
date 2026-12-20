# Spot-check sheet (dev, 23 cases, seed 7)

Fill the last column by hand: does the document text support the expected label?

## cpap_014 — profile `p05_no_support` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1992-05-19` / `- Obstructive sleep apnea (G47.33), added 2026-09-23` | |
| CPAP-01 | met | planted |  | `Study date: 2026-09-23` / `Date of service: 2026-09-07` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Elena Petrova, MD (treating physician)` / `Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Attended in-laboratory polysomnography (PSG)` | |
| CPAP-04 | missing | planted |  | `RDI: 11.7 events/hour` | |
| CPAP-05 | missing | planted |  | `RDI: 11.7 events/hour` | |
| CPAP-06 | met | planted |  | `Total sleep time: 4.7 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_014</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Risa Bartell
Date of service: 2026-09-07
Provider: Dr. Elena Petrova, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: none significant.
Family history: noncontributory.
Exam: BMI 39.0, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_014</summary>

```
SLEEP STUDY ORDER
Order date: 2026-09-08
Patient: Risa Bartell
Ordered by: Dr. Elena Petrova, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_014</summary>

```
PROBLEM LIST
Patient: Risa Bartell
- Obstructive sleep apnea (G47.33), added 2026-09-23
```

</details>

<details><summary>sleep_report_014</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Risa Bartell
DOB: 1992-05-19
Study date: 2026-09-23
Referring physician: Dr. Elena Petrova
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Summit Sleep Laboratory
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total sleep time: 4.7 hours
Total apneas + hypopneas: 55
RDI: 11.7 events/hour
Oxygen saturation nadir: 82%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_015 — profile `complete_ahi15` — expected documentation_complete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted | messy_format | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 11/27/1992` / `- Obstructive sleep apnea (G47.33), added 09/12/2026` | |
| CPAP-01 | met | planted | messy_format | `Study date: 09/12/2026` / `Date of service: 08/01/2026` / `pt seen in clinic today for eval of suspected OSA.` | |
| CPAP-02 | met | planted | messy_format | `Ordered by: Dr. Elena Petrova, MD (treating physician)` / `Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted | messy_format | `HSAT type III (4 ch: airflow/effort/HR/SpO2)` | |
| CPAP-04 | met | planted | messy_format | `AHI= 40.5 ev/hr` | |
| CPAP-05 | missing | planted | messy_format | `AHI= 40.5 ev/hr` | |
| CPAP-06 | met | planted | messy_format | `Total recording time: 6.2 hours` | |
| CPAP-07 | met | planted | messy_format | `hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat` | |

<details><summary>office_note_015</summary>

```
OFFICE VISIT NOTE
Clinic : Riverside Family Medicine
PATIENT : EMILIA HERMAN
Date of service: 08/01/2026
Provider: Dr. Elena Petrova, MD
VISIT TYPE:IN-PERSON OFFICE VISIT

HISTORY OF PRESENT ILLNESS:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and witnessed pauses in breathing. 

PAST MEDICAL HISTORY : CHRONIC SINUSITIS, LOSS OF TEETH.
Family history: noncontributory.
Exam: BMI 38.0, neck circumference 16 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_015</summary>

```
SLEEP STUDY ORDER
ORDER DATE:  08/02/2026
Patient:  Emilia Herman
Ordered by: Dr. Elena Petrova, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_015</summary>

```
PROBLEM LIST
PATIENT:EMILIA HERMAN
- Chronic sinusitis (onset 2022)
- Loss of teeth (onset 2011)
- Obstructive sleep apnea (G47.33), added 09/12/2026
```

</details>

<details><summary>sleep_report_015</summary>

```
SLEEP STUDY REPORT
Facility : Summit Sleep Laboratory
Patient:Emilia Herman
DOB: 11/27/1992
Study date: 09/12/2026
REFERRING PHYSICIAN:DR. ELENA PETROVA
HSAT type III (4 ch: airflow/effort/HR/SpO2)
SETTING:PATIENT HOME
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.2 hours
Total apneas + hypopneas: 251
AHI= 40.5 ev/hr
Oxygen saturation nadir : 81%
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_017 — profile `p06_ambiguous` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 1954-05-18` / `- Obstructive sleep apnea (G47.33), added 2026-10-08` | |
| CPAP-01 | met | planted |  | `Study date: 2026-10-08` / `Date of service: 2026-09-07` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Rahul Mehra, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` | |
| CPAP-04 | met | planted |  | `AHI: 46.1 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 46.1 events/hour` | |
| CPAP-06 | unclear | ambiguous |  | `Total recording time: see technician log (not in this summary)` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_017</summary>

```
OFFICE VISIT NOTE
Clinic: Northgate Primary Care
Patient: Queenie Hagenes
Date of service: 2026-09-07
Provider: Dr. Rahul Mehra, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: none significant.
Family history: noncontributory.
Exam: BMI 32.4, neck circumference 19 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_017</summary>

```
SLEEP STUDY ORDER
Order date: 2026-09-09
Patient: Queenie Hagenes
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_017</summary>

```
PROBLEM LIST
Patient: Queenie Hagenes
- Obstructive sleep apnea (G47.33), added 2026-10-08
```

</details>

<details><summary>sleep_report_017</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Queenie Hagenes
DOB: 1954-05-18
Study date: 2026-10-08
Referring physician: Dr. Rahul Mehra
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: see technician log (not in this summary)
Total apneas + hypopneas: 254
AHI: 46.1 events/hour
Oxygen saturation nadir: 81%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_019 — profile `p02_ambiguous` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted | messy_format | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 12/27/1984` / `- Obstructive sleep apnea (G47.33), added 06/01/2026` | |
| CPAP-01 | met | planted | messy_format | `Study date: 06/01/2026` / `Date of service: 05/07/2026` / `pt seen in clinic today for eval of suspected OSA.` | |
| CPAP-02 | unclear | ambiguous | messy_format | `Ordered by: ________ (signature missing; requested via sleep clinic)` / `Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted | messy_format | `HSAT type III (4 ch: airflow/effort/HR/SpO2)` | |
| CPAP-04 | met | planted | messy_format | `AHI= 27.9 ev/hr` | |
| CPAP-05 | missing | planted | messy_format | `AHI= 27.9 ev/hr` | |
| CPAP-06 | met | planted | messy_format | `Total recording time: 5.5 hours` | |
| CPAP-07 | met | planted | messy_format | `hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat` | |

<details><summary>office_note_019</summary>

```
OFFICE VISIT NOTE
Clinic : Northgate Primary Care
Patient:  Sherwood Jenkins
Date of service: 05/07/2026
Provider: Dr. Owen Castellano, MD
Visit type : in-person office visit

HISTORY OF PRESENT ILLNESS:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history : Anemia, Chronic kidney disease stage 1, Disorder of kidney due to diabetes mellitus, Loss of teeth.
Family history: noncontributory.
Exam: BMI 40.5, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_019</summary>

```
SLEEP STUDY ORDER
Order date:05/07/2026
Patient:Sherwood Jenkins
Ordered by: ________ (signature missing; requested via sleep clinic)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_019</summary>

```
PROBLEM LIST
Patient:  Sherwood Jenkins
- Anemia (onset 2010)
- Chronic kidney disease stage 1 (onset 2014)
- Disorder of kidney due to diabetes mellitus (onset 2022)
- Loss of teeth (onset 2019)
- Obstructive sleep apnea (G47.33), added 06/01/2026
```

</details>

<details><summary>sleep_report_019</summary>

```
SLEEP STUDY REPORT
Facility:  Lakeshore Sleep Disorders Center
PATIENT:SHERWOOD JENKINS
DOB: 12/27/1984
Study date: 06/01/2026
REFERRING PHYSICIAN:DR. OWEN CASTELLANO
HSAT type III (4 ch: airflow/effort/HR/SpO2)
Setting:patient home
Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

RESULTS
Total recording time: 5.5 hours
Total apneas + hypopneas: 153
AHI= 27.9 ev/hr
Oxygen saturation nadir:  85%
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Samuel Brightwater, MD
```

</details>

## cpap_024 — profile `p07_absent` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1956-03-18` / `- Obstructive sleep apnea (G47.33), added 2026-04-27` | |
| CPAP-01 | met | planted |  | `Study date: 2026-04-27` / `Date of service: 2026-03-25` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Rahul Mehra, MD (treating physician)` / `Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` | |
| CPAP-04 | missing | planted |  | `AHI: 6.8 events/hour` | |
| CPAP-05 | met | planted |  | `AHI: 6.8 events/hour` / `Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 15.` | |
| CPAP-06 | met | planted |  | `Total recording time: 6.1 hours` | |
| CPAP-07 | missing | absent |  |  | |

<details><summary>office_note_024</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Christen Ferry
Date of service: 2026-03-25
Provider: Dr. Rahul Mehra, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 15. 

Past medical history: Metabolic syndrome X, Osteoarthritis of knee, Osteoporosis.
Family history: noncontributory.
Exam: BMI 31.7, neck circumference 17 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_024</summary>

```
SLEEP STUDY ORDER
Order date: 2026-03-27
Patient: Christen Ferry
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_024</summary>

```
PROBLEM LIST
Patient: Christen Ferry
- Metabolic syndrome X (onset 2022)
- Osteoarthritis of knee (onset 2024)
- Osteoporosis (onset 2020)
- Obstructive sleep apnea (G47.33), added 2026-04-27
```

</details>

<details><summary>sleep_report_024</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Christen Ferry
DOB: 1956-03-18
Study date: 2026-04-27
Referring physician: Dr. Rahul Mehra
Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.1 hours
Total apneas + hypopneas: 41
AHI: 6.8 events/hour
Oxygen saturation nadir: 82%

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
```

</details>

## cpap_031 — profile `p02_absent` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1952-08-04` / `- Obstructive sleep apnea (G47.33), added 2026-01-25` | |
| CPAP-01 | met | planted |  | `Study date: 2026-01-25` / `Date of service: 2026-01-09` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | missing | absent |  |  | |
| CPAP-03 | met | planted |  | `Study type: Attended in-laboratory polysomnography (PSG)` | |
| CPAP-04 | missing | planted |  | `AHI: 7.9 events/hour` | |
| CPAP-05 | met | planted |  | `AHI: 7.9 events/hour` / `Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 14.` | |
| CPAP-06 | met | planted |  | `Total sleep time: 5.8 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_031</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Augustus Trantow
Date of service: 2026-01-09
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 14. 

Past medical history: Atrial fibrillation, Osteoarthritis of hip.
Family history: noncontributory.
Exam: BMI 28.3, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>problem_list_031</summary>

```
PROBLEM LIST
Patient: Augustus Trantow
- Atrial fibrillation (onset 2025)
- Osteoarthritis of hip (onset 2015)
- Obstructive sleep apnea (G47.33), added 2026-01-25
```

</details>

<details><summary>sleep_report_031</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Augustus Trantow
DOB: 1952-08-04
Study date: 2026-01-25
Referring physician: Dr. Grace Lindqvist
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Lakeshore Sleep Disorders Center
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total sleep time: 5.8 hours
Total apneas + hypopneas: 46
AHI: 7.9 events/hour
Oxygen saturation nadir: 82%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_035 — profile `complete_symptom` — expected documentation_complete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1971-09-05` / `- Obstructive sleep apnea (G47.33), added 2026-09-11` | |
| CPAP-01 | met | planted |  | `Study date: 2026-09-11` / `Date of service: 2026-09-03` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Marcus Oyelaran, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` | |
| CPAP-04 | missing | planted |  | `AHI: 5.0 events/hour` | |
| CPAP-05 | met | planted |  | `AHI: 5.0 events/hour` / `Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 16.` | |
| CPAP-06 | met | planted |  | `Total recording time: 5.5 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_035</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Vada Jaskolski
Date of service: 2026-09-03
Provider: Dr. Marcus Oyelaran, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. Reports excessive daytime sleepiness; Epworth Sleepiness Scale score 16. 

Past medical history: none significant.
Family history: noncontributory.
Exam: BMI 39.0, neck circumference 16 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_035</summary>

```
SLEEP STUDY ORDER
Order date: 2026-09-03
Patient: Vada Jaskolski
Ordered by: Dr. Marcus Oyelaran, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_035</summary>

```
PROBLEM LIST
Patient: Vada Jaskolski
- Obstructive sleep apnea (G47.33), added 2026-09-11
```

</details>

<details><summary>sleep_report_035</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Vada Jaskolski
DOB: 1971-09-05
Study date: 2026-09-11
Referring physician: Dr. Marcus Oyelaran
Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 5.5 hours
Total apneas + hypopneas: 28
AHI: 5.0 events/hour
Oxygen saturation nadir: 82%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_050 — profile `p00_no_dx` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | unclear | ambiguous |  | `Impression: Results forwarded to the ordering physician for interpretation.` / `RDI: 50.1 events/hour` / `DOB: 1985-11-11` / `Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.` | |
| CPAP-01 | met | planted |  | `Study date: 2026-05-13` / `Date of service: 2026-04-25` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Owen Castellano, MD (treating physician)` / `Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Attended in-laboratory polysomnography (PSG)` | |
| CPAP-04 | met | planted |  | `RDI: 50.1 events/hour` | |
| CPAP-05 | missing | planted |  | `RDI: 50.1 events/hour` | |
| CPAP-06 | met | planted |  | `Total sleep time: 5.1 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_050</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Ursula Prohaska
Date of service: 2026-04-25
Provider: Dr. Owen Castellano, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Chronic intractable migraine without aura, Dependent drug abuse, Impacted molars.
Family history: noncontributory.
Exam: BMI 27.2, neck circumference 15 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_050</summary>

```
SLEEP STUDY ORDER
Order date: 2026-04-26
Patient: Ursula Prohaska
Ordered by: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_050</summary>

```
PROBLEM LIST
Patient: Ursula Prohaska
- Anemia (onset 2014)
- Chronic intractable migraine without aura (onset 2025)
- Dependent drug abuse (onset 2023)
- Impacted molars (onset 2017)
```

</details>

<details><summary>sleep_report_050</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Ursula Prohaska
DOB: 1985-11-11
Study date: 2026-05-13
Referring physician: Dr. Owen Castellano
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Summit Sleep Laboratory
Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

RESULTS
Total sleep time: 5.1 hours
Total apneas + hypopneas: 256
RDI: 50.1 events/hour
Oxygen saturation nadir: 87%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Results forwarded to the ordering physician for interpretation.
Electronically signed: Dr. Samuel Brightwater, MD
```

</details>

## cpap_075 — profile `p01_after_test` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 1975-10-29` / `- Obstructive sleep apnea (G47.33), added 2026-06-07` | |
| CPAP-01 | missing | planted | eval_after_test | `Study date: 2026-06-07` / `Date of service: 2026-06-19` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Grace Lindqvist, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Attended in-laboratory polysomnography (PSG)` | |
| CPAP-04 | met | planted |  | `AHI: 16.1 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 16.1 events/hour` | |
| CPAP-06 | met | planted |  | `Total sleep time: 5.6 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_075</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Sonja Altenwerth
Date of service: 2026-06-19
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Dependent drug abuse.
Family history: noncontributory.
Exam: BMI 29.3, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_075</summary>

```
SLEEP STUDY ORDER
Order date: 2026-06-02
Patient: Sonja Altenwerth
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_075</summary>

```
PROBLEM LIST
Patient: Sonja Altenwerth
- Anemia (onset 2024)
- Dependent drug abuse (onset 2021)
- Obstructive sleep apnea (G47.33), added 2026-06-07
```

</details>

<details><summary>sleep_report_075</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Sonja Altenwerth
DOB: 1975-10-29
Study date: 2026-06-07
Referring physician: Dr. Grace Lindqvist
Study type: Attended in-laboratory polysomnography (PSG)
Setting: Summit Sleep Laboratory
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total sleep time: 5.6 hours
Total apneas + hypopneas: 90
AHI: 16.1 events/hour
Oxygen saturation nadir: 83%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_081 — profile `p01_absent` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 1960-06-10` / `- Obstructive sleep apnea (G47.33), added 2026-04-07` | |
| CPAP-01 | missing | absent |  |  | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Owen Castellano, MD (treating physician)` / `Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` | |
| CPAP-04 | met | planted |  | `AHI: 33.0 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 33.0 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 5.4 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_081</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Kena Buckridge
Date of service: 2026-03-09
Provider: Dr. Owen Castellano, MD
Visit type: in-person office visit

History of present illness:
Follow-up visit for malignant neoplasm of breast. Medications reviewed and refilled. 

Past medical history: Malignant neoplasm of breast, Non-small cell carcinoma of lung, TNM stage 1, Non-small cell lung cancer, Polyp of colon.
Family history: noncontributory.
Exam: BMI 39.3, neck circumference 19 in, Mallampati III.
Assessment and plan: Stable. Continue current medications.
```

</details>

<details><summary>order_081</summary>

```
SLEEP STUDY ORDER
Order date: 2026-03-12
Patient: Kena Buckridge
Ordered by: Dr. Owen Castellano, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_081</summary>

```
PROBLEM LIST
Patient: Kena Buckridge
- Malignant neoplasm of breast (onset 2010)
- Non-small cell carcinoma of lung, TNM stage 1 (onset 2010)
- Non-small cell lung cancer (onset 2020)
- Polyp of colon (onset 2015)
- Recurrent rectal polyp (onset 2017)
- Obstructive sleep apnea (G47.33), added 2026-04-07
```

</details>

<details><summary>sleep_report_081</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Kena Buckridge
DOB: 1960-06-10
Study date: 2026-04-07
Referring physician: Dr. Owen Castellano
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total recording time: 5.4 hours
Total apneas + hypopneas: 178
AHI: 33.0 events/hour
Oxygen saturation nadir: 83%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_085 — profile `p04_conflicting_ahi` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 1969-09-11` / `- Obstructive sleep apnea (G47.33), added 2026-02-14` | |
| CPAP-01 | met | planted |  | `Study date: 2026-02-14` / `Date of service: 2026-02-01` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Rahul Mehra, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type II device (7 channels)` | |
| CPAP-04 | unclear | ambiguous | conflicting_ahi | `AHI: 15.8 events/hour` / `AHI 12.0 events/hour` | |
| CPAP-05 | missing | planted | conflicting_ahi | `AHI: 15.8 events/hour` / `AHI 12.0 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 6.5 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_085</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Monroe Wilderman
Date of service: 2026-02-01
Provider: Dr. Rahul Mehra, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Chronic sinusitis, Impacted molars.
Family history: noncontributory.
Exam: BMI 38.1, neck circumference 17 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
Addendum (2026-02-22): reviewed this patient's sleep study; AHI 12.0 events/hour.
```

</details>

<details><summary>order_085</summary>

```
SLEEP STUDY ORDER
Order date: 2026-02-04
Patient: Monroe Wilderman
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_085</summary>

```
PROBLEM LIST
Patient: Monroe Wilderman
- Anemia (onset 2022)
- Chronic sinusitis (onset 2022)
- Impacted molars (onset 2022)
- Obstructive sleep apnea (G47.33), added 2026-02-14
```

</details>

<details><summary>sleep_report_085</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Monroe Wilderman
DOB: 1969-09-11
Study date: 2026-02-14
Referring physician: Dr. Rahul Mehra
Study type: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.5 hours
Total apneas + hypopneas: 103
AHI: 15.8 events/hour
Oxygen saturation nadir: 85%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_100 — profile `p03_unspecified` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1984-06-13` / `- Obstructive sleep apnea (G47.33), added 2026-01-24` | |
| CPAP-01 | met | planted |  | `Study date: 2026-01-24` / `Date of service: 2025-12-21` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Elena Petrova, MD (treating physician)` / `Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)` | |
| CPAP-03 | unclear | ambiguous |  | `Study type: Home sleep test` | |
| CPAP-04 | missing | planted |  | `AHI: 13.9 events/hour` | |
| CPAP-05 | met | planted |  | `AHI: 13.9 events/hour` / `- History of stroke (Z86.73)` | |
| CPAP-06 | met | planted |  | `Total recording time: 7.4 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_100</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Blake Kohler
Date of service: 2025-12-21
Provider: Dr. Elena Petrova, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia.
Family history: noncontributory.
Exam: BMI 31.4, neck circumference 17 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_100</summary>

```
SLEEP STUDY ORDER
Order date: 2025-12-22
Patient: Blake Kohler
Ordered by: Dr. Elena Petrova, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_100</summary>

```
PROBLEM LIST
Patient: Blake Kohler
- Anemia (onset 2017)
- History of stroke (Z86.73)
- Obstructive sleep apnea (G47.33), added 2026-01-24
```

</details>

<details><summary>sleep_report_100</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Blake Kohler
DOB: 1984-06-13
Study date: 2026-01-24
Referring physician: Dr. Elena Petrova
Study type: Home sleep test
Setting: patient home
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)

RESULTS
Total recording time: 7.4 hours
Total apneas + hypopneas: 103
AHI: 13.9 events/hour
Oxygen saturation nadir: 89%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
```

</details>

## cpap_107 — profile `p05_negation` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted | messy_format | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 08/15/1954` / `- Obstructive sleep apnea (G47.33), added 04/23/2026` | |
| CPAP-01 | met | planted | messy_format | `Study date: 04/23/2026` / `Date of service: 04/04/2026` / `pt seen in clinic today for eval of suspected OSA.` | |
| CPAP-02 | met | planted | messy_format | `Ordered by: Dr. Dana Whitfield, MD (treating physician)` / `Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted | messy_format | `HSAT - type II device, 7 ch` | |
| CPAP-04 | missing | planted | messy_format | `AHI= 8.8 ev/hr` | |
| CPAP-05 | missing | planted | negation, messy_format | `AHI= 8.8 ev/hr` / `pt denies EDS, insomnia, memory/concentration issues, mood sx` | |
| CPAP-06 | met | planted | messy_format | `Total recording time: 7.4 hours` | |
| CPAP-07 | met | planted | messy_format | `hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat` | |

<details><summary>office_note_107</summary>

```
OFFICE VISIT NOTE
Clinic:  Riverside Family Medicine
PATIENT:  VINCE KERLUKE
Date of service: 04/04/2026
Provider: Dr. Dana Whitfield, MD
Visit type : in-person office visit

History of present illness:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and witnessed pauses in breathing. pt denies EDS, insomnia, memory/concentration issues, mood sx 

Past medical history : Anemia, Chronic sinusitis, Metabolic syndrome X, Osteoarthritis of hip.
Family history: noncontributory.
Exam: BMI 36.2, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_107</summary>

```
SLEEP STUDY ORDER
Order date:04/06/2026
Patient:Vince Kerluke
Ordered by: Dr. Dana Whitfield, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_107</summary>

```
PROBLEM LIST
Patient:Vince Kerluke
- Anemia (onset 2015)
- Chronic sinusitis (onset 2013)
- Metabolic syndrome X (onset 2020)
- Osteoarthritis of hip (onset 2012)
- Obstructive sleep apnea (G47.33), added 04/23/2026
```

</details>

<details><summary>sleep_report_107</summary>

```
SLEEP STUDY REPORT
Facility:Summit Sleep Laboratory
Patient:Vince Kerluke
DOB: 08/15/1954
Study date: 04/23/2026
REFERRING PHYSICIAN:  DR. DANA WHITFIELD
HSAT - type II device, 7 ch
SETTING : PATIENT HOME
Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

RESULTS
Total recording time: 7.4 hours
Total apneas + hypopneas: 65
AHI= 8.8 ev/hr
Oxygen saturation nadir:  82%
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Samuel Brightwater, MD
```

</details>

## cpap_110 — profile `p07_3pct` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 1991-09-03` / `- Obstructive sleep apnea (G47.33), added 2026-05-31` | |
| CPAP-01 | met | planted |  | `Study date: 2026-05-31` / `Date of service: 2026-05-21` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Marcus Oyelaran, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` | |
| CPAP-04 | met | planted |  | `AHI: 25.1 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 25.1 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 7.3 hours` | |
| CPAP-07 | missing | planted | hypopnea_3pct | `Scoring: hypopneas were scored for a ≥30% reduction in airflow lasting ≥10 seconds with ≥3% oxygen desaturation or an arousal (AASM recommended rule).` | |

<details><summary>office_note_110</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Brooks Hilpert
Date of service: 2026-05-21
Provider: Dr. Marcus Oyelaran, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Chronic kidney disease stage 1, Chronic kidney disease stage 2, Chronic sinusitis, Disorder of kidney due to diabetes mellitus.
Family history: noncontributory.
Exam: BMI 29.8, neck circumference 19 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_110</summary>

```
SLEEP STUDY ORDER
Order date: 2026-05-21
Patient: Brooks Hilpert
Ordered by: Dr. Marcus Oyelaran, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_110</summary>

```
PROBLEM LIST
Patient: Brooks Hilpert
- Chronic kidney disease stage 1 (onset 2014)
- Chronic kidney disease stage 2 (onset 2018)
- Chronic sinusitis (onset 2019)
- Disorder of kidney due to diabetes mellitus (onset 2018)
- Microalbuminuria due to type 2 diabetes mellitus (onset 2023)
- Obstructive sleep apnea (G47.33), added 2026-05-31
```

</details>

<details><summary>sleep_report_110</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Brooks Hilpert
DOB: 1991-09-03
Study date: 2026-05-31
Referring physician: Dr. Marcus Oyelaran
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 7.3 hours
Total apneas + hypopneas: 183
AHI: 25.1 events/hour
Oxygen saturation nadir: 80%
Scoring: hypopneas were scored for a ≥30% reduction in airflow lasting ≥10 seconds with ≥3% oxygen desaturation or an arousal (AASM recommended rule).

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_112 — profile `p01_undated` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 1965-12-16` / `- Obstructive sleep apnea (G47.33), added 2026-09-07` | |
| CPAP-01 | unclear | ambiguous |  | `Study date: 2026-09-07` / `Date of service: [not recorded]` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Rahul Mehra, MD (treating physician)` / `Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` | |
| CPAP-04 | met | planted |  | `AHI: 41.3 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 41.3 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 7.4 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_112</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Ramiro Olivares
Date of service: [not recorded]
Provider: Dr. Rahul Mehra, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Chronic sinusitis, Hyperlipidemia, Osteoarthritis of knee.
Family history: noncontributory.
Exam: BMI 39.5, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_112</summary>

```
SLEEP STUDY ORDER
Order date: 2026-07-26
Patient: Ramiro Olivares
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_112</summary>

```
PROBLEM LIST
Patient: Ramiro Olivares
- Chronic sinusitis (onset 2021)
- Hyperlipidemia (onset 2020)
- Osteoarthritis of knee (onset 2020)
- Obstructive sleep apnea (G47.33), added 2026-09-07
```

</details>

<details><summary>sleep_report_112</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Ramiro Olivares
DOB: 1965-12-16
Study date: 2026-09-07
Referring physician: Dr. Rahul Mehra
Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

RESULTS
Total recording time: 7.4 hours
Total apneas + hypopneas: 306
AHI: 41.3 events/hour
Oxygen saturation nadir: 88%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Samuel Brightwater, MD
```

</details>

## cpap_132 — profile `p05_family_history` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1976-01-26` / `- Obstructive sleep apnea (G47.33), added 2026-03-09` | |
| CPAP-01 | met | planted |  | `Study date: 2026-03-09` / `Date of service: 2026-02-15` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Grace Lindqvist, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` | |
| CPAP-04 | missing | planted |  | `AHI: 7.3 events/hour` | |
| CPAP-05 | missing | planted | family_history | `AHI: 7.3 events/hour` / `Family history: father with hypertension; mother had a stroke at 70.` | |
| CPAP-06 | met | planted |  | `Total recording time: 7.0 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_132</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Lang Brown
Date of service: 2026-02-15
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Chronic sinusitis, Idiopathic atrophic hypothyroidism.
Family history: father with hypertension; mother had a stroke at 70.
Exam: BMI 28.8, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_132</summary>

```
SLEEP STUDY ORDER
Order date: 2026-02-17
Patient: Lang Brown
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_132</summary>

```
PROBLEM LIST
Patient: Lang Brown
- Anemia (onset 2024)
- Chronic sinusitis (onset 2022)
- Idiopathic atrophic hypothyroidism (onset 2021)
- Obstructive sleep apnea (G47.33), added 2026-03-09
```

</details>

<details><summary>sleep_report_132</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Lang Brown
DOB: 1976-01-26
Study date: 2026-03-09
Referring physician: Dr. Grace Lindqvist
Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 7.0 hours
Total apneas + hypopneas: 51
AHI: 7.3 events/hour
Oxygen saturation nadir: 90%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_139 — profile `complete_condition` — expected documentation_complete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, mild (G47.33).` / `DOB: 1966-07-06` / `- Obstructive sleep apnea (G47.33), added 2026-07-10` | |
| CPAP-01 | met | planted |  | `Study date: 2026-07-10` / `Date of service: 2026-06-19` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Priya Raman, MD (treating physician)` / `Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` | |
| CPAP-04 | missing | planted |  | `AHI: 8.8 events/hour` | |
| CPAP-05 | met | planted |  | `AHI: 8.8 events/hour` / `- Essential hypertension (I10)` | |
| CPAP-06 | met | planted |  | `Total recording time: 4.9 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_139</summary>

```
OFFICE VISIT NOTE
Clinic: Riverside Family Medicine
Patient: Kiara Shields
Date of service: 2026-06-19
Provider: Dr. Priya Raman, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Hyperlipidemia.
Family history: noncontributory.
Exam: BMI 34.3, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_139</summary>

```
SLEEP STUDY ORDER
Order date: 2026-06-19
Patient: Kiara Shields
Ordered by: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_139</summary>

```
PROBLEM LIST
Patient: Kiara Shields
- Anemia (onset 2018)
- Hyperlipidemia (onset 2023)
- Essential hypertension (I10)
- Obstructive sleep apnea (G47.33), added 2026-07-10
```

</details>

<details><summary>sleep_report_139</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Kiara Shields
DOB: 1966-07-06
Study date: 2026-07-10
Referring physician: Dr. Priya Raman
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)

RESULTS
Total recording time: 4.9 hours
Total apneas + hypopneas: 43
AHI: 8.8 events/hour
Oxygen saturation nadir: 86%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, mild (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
```

</details>

## cpap_143 — profile `p03_type4_2ch` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 1952-11-26` / `- Obstructive sleep apnea (G47.33), added 2026-09-20` | |
| CPAP-01 | met | planted |  | `Study date: 2026-09-20` / `Date of service: 2026-08-27` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Dana Whitfield, MD (treating physician)` / `Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)` | |
| CPAP-03 | missing | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 2 channels (SpO2, heart rate)` | |
| CPAP-04 | met | planted |  | `AHI: 37.2 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 37.2 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 4.7 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_143</summary>

```
OFFICE VISIT NOTE
Clinic: Northgate Primary Care
Patient: Berta López
Date of service: 2026-08-27
Provider: Dr. Dana Whitfield, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Anemia, Localized, primary osteoarthritis of the hand.
Family history: noncontributory.
Exam: BMI 27.2, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_143</summary>

```
SLEEP STUDY ORDER
Order date: 2026-08-27
Patient: Berta López
Ordered by: Dr. Dana Whitfield, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_143</summary>

```
PROBLEM LIST
Patient: Berta López
- Anemia (onset 2013)
- Localized, primary osteoarthritis of the hand (onset 2015)
- Obstructive sleep apnea (G47.33), added 2026-09-20
```

</details>

<details><summary>sleep_report_143</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Berta López
DOB: 1952-11-26
Study date: 2026-09-20
Referring physician: Dr. Dana Whitfield
Study type: Unattended home sleep apnea test, Type IV device recording 2 channels (SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Victor Nakamura, MD (board certified, sleep medicine)

RESULTS
Total recording time: 4.7 hours
Total apneas + hypopneas: 175
AHI: 37.2 events/hour
Oxygen saturation nadir: 83%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Victor Nakamura, MD
```

</details>

## cpap_151 — profile `p06_short_fail` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 1979-02-25` / `- Obstructive sleep apnea (G47.33), added 2026-09-24` | |
| CPAP-01 | met | planted |  | `Study date: 2026-09-24` / `Date of service: 2026-08-29` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Priya Raman, MD (treating physician)` / `Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type II device (7 channels)` | |
| CPAP-04 | met | planted |  | `AHI: 16.0 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 16.0 events/hour` | |
| CPAP-06 | missing | planted |  | `Total recording time: 1.5 hours` / `Total apneas + hypopneas: 24` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_151</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Ferdinand Fadel
Date of service: 2026-08-29
Provider: Dr. Priya Raman, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Chronic sinusitis, Hyperlipidemia.
Family history: noncontributory.
Exam: BMI 30.9, neck circumference 15 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_151</summary>

```
SLEEP STUDY ORDER
Order date: 2026-08-31
Patient: Ferdinand Fadel
Ordered by: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_151</summary>

```
PROBLEM LIST
Patient: Ferdinand Fadel
- Chronic sinusitis (onset 2015)
- Hyperlipidemia (onset 2019)
- Obstructive sleep apnea (G47.33), added 2026-09-24
```

</details>

<details><summary>sleep_report_151</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Ferdinand Fadel
DOB: 1979-02-25
Study date: 2026-09-24
Referring physician: Dr. Priya Raman
Study type: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total recording time: 1.5 hours
Total apneas + hypopneas: 24
AHI: 16.0 events/hour
Oxygen saturation nadir: 89%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_152 — profile `complete_short_ok` — expected documentation_complete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 1987-08-19` / `- Obstructive sleep apnea (G47.33), added 2026-03-01` | |
| CPAP-01 | met | planted |  | `Study date: 2026-03-01` / `Date of service: 2026-02-16` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Grace Lindqvist, MD (treating physician)` / `Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type II device (7 channels)` | |
| CPAP-04 | met | planted |  | `AHI: 33.3 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 33.3 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 1.5 hours` / `Total apneas + hypopneas: 50` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_152</summary>

```
OFFICE VISIT NOTE
Clinic: Northgate Primary Care
Patient: Cris Homenick
Date of service: 2026-02-16
Provider: Dr. Grace Lindqvist, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: none significant.
Family history: noncontributory.
Exam: BMI 35.4, neck circumference 18 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_152</summary>

```
SLEEP STUDY ORDER
Order date: 2026-02-18
Patient: Cris Homenick
Ordered by: Dr. Grace Lindqvist, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_152</summary>

```
PROBLEM LIST
Patient: Cris Homenick
- Obstructive sleep apnea (G47.33), added 2026-03-01
```

</details>

<details><summary>sleep_report_152</summary>

```
SLEEP STUDY REPORT
Facility: Lakeshore Sleep Disorders Center
Patient: Cris Homenick
DOB: 1987-08-19
Study date: 2026-03-01
Referring physician: Dr. Grace Lindqvist
Study type: Unattended home sleep apnea test, Type II device (7 channels)
Setting: patient home
Interpreting and supervising physician: Dr. Ruth Abernathy, MD (board certified, sleep medicine)

RESULTS
Total recording time: 1.5 hours
Total apneas + hypopneas: 50
AHI: 33.3 events/hour
Oxygen saturation nadir: 81%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Ruth Abernathy, MD
```

</details>

## cpap_164 — profile `p03_oximetry` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted | messy_format | `Impression: Obstructive sleep apnea, severe (G47.33).` / `DOB: 02/15/1991` / `- Obstructive sleep apnea (G47.33), added 03/28/2026` | |
| CPAP-01 | met | planted | messy_format | `Study date: 03/28/2026` / `Date of service: 02/21/2026` / `pt seen in clinic today for eval of suspected OSA.` | |
| CPAP-02 | met | planted | messy_format | `Ordered by: Dr. Rahul Mehra, MD (treating physician)` / `Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)` | |
| CPAP-03 | missing | planted | messy_format | `overnight home oximetry` | |
| CPAP-04 | met | planted | messy_format | `AHI= 38.7 ev/hr` | |
| CPAP-05 | missing | planted | messy_format | `AHI= 38.7 ev/hr` | |
| CPAP-06 | met | planted | messy_format | `Total recording time: 5.6 hours` | |
| CPAP-07 | met | planted | messy_format | `hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat` | |

<details><summary>office_note_164</summary>

```
OFFICE VISIT NOTE
Clinic:Harbor View Internal Medicine
PATIENT:LUIGI BRUEN
Date of service: 02/21/2026
Provider: Dr. Rahul Mehra, MD
Visit type:  in-person office visit

History of present illness:
pt seen in clinic today for eval of suspected OSA. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history:none significant.
Family history: noncontributory.
Exam: BMI 40.3, neck circumference 19 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_164</summary>

```
SLEEP STUDY ORDER
Order date:  02/23/2026
PATIENT:LUIGI BRUEN
Ordered by: Dr. Rahul Mehra, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_164</summary>

```
PROBLEM LIST
Patient : Luigi Bruen
- Obstructive sleep apnea (G47.33), added 03/28/2026
```

</details>

<details><summary>sleep_report_164</summary>

```
SLEEP STUDY REPORT
Facility:  Summit Sleep Laboratory
Patient:Luigi Bruen
DOB: 02/15/1991
Study date: 03/28/2026
Referring physician : Dr. Rahul Mehra
overnight home oximetry
Setting:  patient home
Interpreting and supervising physician: Dr. Samuel Brightwater, MD (board certified, sleep medicine)

RESULTS
Total recording time: 5.6 hours
Total apneas + hypopneas: 217
AHI= 38.7 ev/hr
OXYGEN SATURATION NADIR:80%
hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat

Impression: Obstructive sleep apnea, severe (G47.33).
Electronically signed: Dr. Samuel Brightwater, MD
```

</details>

## cpap_166 — profile `p00_low_ahi` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | missing | planted | negation | `Impression: No obstructive sleep apnea (AHI below 5).` / `DOB: 1953-02-21` | |
| CPAP-01 | met | planted |  | `Study date: 2026-09-01` / `Date of service: 2026-07-18` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Priya Raman, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)` | |
| CPAP-04 | missing | planted |  | `AHI: 3.7 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 3.7 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 6.6 hours` | |
| CPAP-07 | met | planted |  | `Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.` | |

<details><summary>office_note_166</summary>

```
OFFICE VISIT NOTE
Clinic: Harbor View Internal Medicine
Patient: Francis Russel
Date of service: 2026-07-18
Provider: Dr. Priya Raman, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Chronic sinusitis, Hyperlipidemia, Leukemia, disease, Osteoarthritis of hip.
Family history: noncontributory.
Exam: BMI 39.3, neck circumference 15 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_166</summary>

```
SLEEP STUDY ORDER
Order date: 2026-07-21
Patient: Francis Russel
Ordered by: Dr. Priya Raman, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_166</summary>

```
PROBLEM LIST
Patient: Francis Russel
- Chronic sinusitis (onset 2023)
- Hyperlipidemia (onset 2023)
- Leukemia, disease (onset 2022)
- Osteoarthritis of hip (onset 2012)
```

</details>

<details><summary>sleep_report_166</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Francis Russel
DOB: 1953-02-21
Study date: 2026-09-01
Referring physician: Dr. Priya Raman
Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, respiratory effort, heart rate, SpO2)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.6 hours
Total apneas + hypopneas: 24
AHI: 3.7 events/hour
Oxygen saturation nadir: 90%
Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal movement lasting ≥10 seconds with ≥4% oxygen desaturation.

Impression: No obstructive sleep apnea (AHI below 5).
Electronically signed: Dr. Helen Okafor, MD
```

</details>

## cpap_168 — profile `p07_vague` — expected documentation_incomplete

| Criterion | Expected | Planting | Hard cases | Planted text | Label OK? |
|---|---|---|---|---|---|
| CPAP-00 | met | planted |  | `Impression: Obstructive sleep apnea, moderate (G47.33).` / `DOB: 1975-08-31` / `- Obstructive sleep apnea (G47.33), added 2026-07-11` | |
| CPAP-01 | met | planted |  | `Study date: 2026-07-11` / `Date of service: 2026-07-01` / `Patient seen in person today for evaluation of suspected obstructive sleep apnea.` | |
| CPAP-02 | met | planted |  | `Ordered by: Dr. Dana Whitfield, MD (treating physician)` / `Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)` | |
| CPAP-03 | met | planted |  | `Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)` | |
| CPAP-04 | met | planted |  | `AHI: 27.2 events/hour` | |
| CPAP-05 | missing | planted |  | `AHI: 27.2 events/hour` | |
| CPAP-06 | met | planted |  | `Total recording time: 6.8 hours` | |
| CPAP-07 | unclear | ambiguous |  | `Scoring: events were scored according to the current AASM Scoring Manual.` | |

<details><summary>office_note_168</summary>

```
OFFICE VISIT NOTE
Clinic: Northgate Primary Care
Patient: Alfredo McDermott
Date of service: 2026-07-01
Provider: Dr. Dana Whitfield, MD
Visit type: in-person office visit

History of present illness:
Patient seen in person today for evaluation of suspected obstructive sleep apnea. Bed partner reports loud snoring and witnessed pauses in breathing. 

Past medical history: Fibromyalgia.
Family history: noncontributory.
Exam: BMI 28.7, neck circumference 19 in, Mallampati III.
Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered.
```

</details>

<details><summary>order_168</summary>

```
SLEEP STUDY ORDER
Order date: 2026-07-01
Patient: Alfredo McDermott
Ordered by: Dr. Dana Whitfield, MD (treating physician)
Indication: suspected obstructive sleep apnea (G47.30)
Test requested: diagnostic sleep study
```

</details>

<details><summary>problem_list_168</summary>

```
PROBLEM LIST
Patient: Alfredo McDermott
- Fibromyalgia (onset 2013)
- Obstructive sleep apnea (G47.33), added 2026-07-11
```

</details>

<details><summary>sleep_report_168</summary>

```
SLEEP STUDY REPORT
Facility: Summit Sleep Laboratory
Patient: Alfredo McDermott
DOB: 1975-08-31
Study date: 2026-07-11
Referring physician: Dr. Dana Whitfield
Study type: Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, heart rate)
Setting: patient home
Interpreting and supervising physician: Dr. Helen Okafor, MD (board certified, sleep medicine)

RESULTS
Total recording time: 6.8 hours
Total apneas + hypopneas: 185
AHI: 27.2 events/hour
Oxygen saturation nadir: 80%
Scoring: events were scored according to the current AASM Scoring Manual.

Impression: Obstructive sleep apnea, moderate (G47.33).
Electronically signed: Dr. Helen Okafor, MD
```

</details>
