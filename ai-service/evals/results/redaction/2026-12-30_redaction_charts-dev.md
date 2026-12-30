# Redaction eval, dev (12 charts, 45 pages)

Recall 1.0 (180/180 planted spans covered), precision 1.0 (180 redacted spans). spaCy `en_core_web_lg`.

| planted entity | covered | recall |
|---|---|---|
| DATE_OF_BIRTH | 45/45 | 1.0 |
| MEMBER_ID | 11/11 | 1.0 |
| MRN | 45/45 | 1.0 |
| PERSON | 68/68 | 1.0 |
| PHONE_NUMBER | 11/11 | 1.0 |

| redacted entity | true | precision |
|---|---|---|
| DATE_OF_BIRTH | 45/45 | 1.0 |
| MEMBER_ID | 11/11 | 1.0 |
| MRN | 45/45 | 1.0 |
| PERSON | 68/68 | 1.0 |
| PHONE_NUMBER | 11/11 | 1.0 |

Leaks: 0. False positives: 0.
