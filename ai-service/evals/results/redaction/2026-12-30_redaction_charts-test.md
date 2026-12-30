# Redaction eval, test (8 charts, 32 pages)

Recall 1.0 (125/125 planted spans covered), precision 1.0 (125 redacted spans). spaCy `en_core_web_lg`.

| planted entity | covered | recall |
|---|---|---|
| DATE_OF_BIRTH | 32/32 | 1.0 |
| MEMBER_ID | 7/7 | 1.0 |
| MRN | 32/32 | 1.0 |
| PERSON | 47/47 | 1.0 |
| PHONE_NUMBER | 7/7 | 1.0 |

| redacted entity | true | precision |
|---|---|---|
| DATE_OF_BIRTH | 32/32 | 1.0 |
| MEMBER_ID | 7/7 | 1.0 |
| MRN | 32/32 | 1.0 |
| PERSON | 47/47 | 1.0 |
| PHONE_NUMBER | 7/7 | 1.0 |

Leaks: 0. False positives: 0.

| target | min | value | met |
|---|---|---|---|
| recall | 1.0 | 1.0 | yes |
| precision | 0.9 | 1.0 | yes |
