# PDF extraction eval, dev (12 charts)

Prompt `extract_v3`, model `gpt-4.1-mini`, OCR tesseract 5.5.1 (psm 4, lang eng). New calls 50 (113678 tokens, $0.0636), cached replies 6.

| charts | system | accuracy | conflict recall | traced to page | all sources |
|---|---|---|---|---|---|
| all | pdf | 0.9917 | 1.0 | 1.0 | 1.0 |
| all | pasted | 0.9833 | 0.0 | - | - |
| seen_formats | pdf | 0.9917 | 1.0 | 1.0 | 1.0 |
| seen_formats | pasted | 0.9833 | 0.0 | - | - |

| chart | variant | held out | pdf correct | pasted correct |
|---|---|---|---|---|
| chart-01 | complete | - | 10/10 | 10/10 |
| chart-02 | complete | - | 10/10 | 10/10 |
| chart-03 | negated | - | 10/10 | 10/10 |
| chart-04 | negated | - | 10/10 | 10/10 |
| chart-05 | absent | - | 10/10 | 10/10 |
| chart-06 | conflict_pt | - | 10/10 | 9/10 |
| chart-07 | agreement | - | 10/10 | 10/10 |
| chart-08 | conflict_symptoms | - | 10/10 | 9/10 |
| chart-09 | out_of_scope | - | 9/10 | 10/10 |
| chart-10 | complete | - | 10/10 | 10/10 |
| chart-11 | agreement | - | 10/10 | 10/10 |
| chart-12 | negated | - | 10/10 | 10/10 |
