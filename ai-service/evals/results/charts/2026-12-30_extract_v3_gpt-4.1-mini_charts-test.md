# PDF extraction eval, test (8 charts)

Prompt `extract_v3`, model `gpt-4.1-mini`, OCR tesseract 5.5.1 (psm 4, lang eng). New calls 31 (71083 tokens, $0.0393), cached replies 8.

| charts | system | accuracy | conflict recall | traced to page | all sources |
|---|---|---|---|---|---|
| all | pdf | 0.9875 | 1.0 | 1.0 | 1.0 |
| all | pasted | 0.95 | 0.0 | - | - |
| seen_formats | pdf | 0.975 | - | 1.0 | - |
| seen_formats | pasted | 0.925 | - | - | - |
| held_out_formats | pdf | 1.0 | 1.0 | 1.0 | 1.0 |
| held_out_formats | pasted | 0.975 | 0.0 | - | - |

| chart | variant | held out | pdf correct | pasted correct |
|---|---|---|---|---|
| chart-13 | complete | pt_log | 10/10 | 10/10 |
| chart-14 | complete | fax_referral | 10/10 | 10/10 |
| chart-15 | negated | - | 10/10 | 10/10 |
| chart-16 | conflict_pt | pt_log | 10/10 | 9/10 |
| chart-17 | agreement | fax_referral | 10/10 | 10/10 |
| chart-18 | absent | - | 9/10 | 9/10 |
| chart-19 | out_of_scope | - | 10/10 | 8/10 |
| chart-20 | complete | - | 10/10 | 10/10 |

| target | value | met |
|---|---|---|
| all pdf accuracy ≥ 0.95 | 0.9875 | yes |
| all pdf accuracy within 0.03 of pasted | 0.9875 | yes |
| all pdf traced ≥ 0.95 | 1.0 | yes |
| all pdf conflict_recall ≥ 1.0 | 1.0 | yes |
| held_out_formats pdf accuracy ≥ 0.9 | 1.0 | yes |
