# Prompt tuning log (plan step 4): 23-case dev subset, at most 4 rounds

Subset: [subset-dev.json](subset-dev.json) (first dev case of each profile by case ID). Scores per
round are in `field-eval-tune-r<N>-<prompt>.json` in this folder (answer keys cpap-ds-v3.1, OCR quote
grounding rate 0.10). Each round's prompt is its own file in
`packs/medicare/dme-mac/cpap/v1.2/prompts/`; a prompt is never edited after a run used it.

Caveat: extract-v2 was written from the v1 error analysis on all 96 dev cases (plan step 2), not only
this subset, so the full-dev check on the 73 other cases is not fully independent of tuning. The
test split is untouched.

| Round | Prompt | Schema | Value P | Value R | Value F1 | Unusable detected (case) | Unusable pairs TP/FP/FN | Correct "not found" |
|---|---|---|---|---|---|---|---|---|
| 0 | extract-v1 (cache replay) | 1 | 0.966 | 0.801 | 0.876 | 0 of 7 | 0/0/8 | 1.000 (n=47) |
| 1 | extract-v2 | 2 | 0.969 | 0.829 | 0.894 | 3 of 7 | 3/34/5 | 0.957 (n=47) |
| 2 | extract-v2.1 | 2 | 0.989 | 0.905 | 0.945 | 2 of 7 | 1/24/7 | 1.000 (n=47) |
| 3 | extract-v2.2 | 2 | 0.994 | 0.953 | 0.973 | 1 of 7 | 1/6/7 | 1.000 (n=47) |

## Round 1 (2026-12-21): extract-v2

Run `tune-r1-extract-v2`: 103 model calls, none failed, 39.3 s per call. **Run on battery** at the
owner's instruction (2026-12-20, "Run on battery anyway"; overrides plan decision 2 for this round;
battery 55% -> 16%). Decoding is deterministic, so battery affects speed, not answers.

What improved: birth date recall 0.83 -> 0.95, channels 0.11 -> 0.42, event count 0.30 -> 0.48,
index type 0.86 -> 0.94; 3 unusable mentions found, all with correct quotes.

What went wrong:
- 34 spurious "unusable" answers. 17 are orders that do name the physician: the field description in
  fields.yaml says "A blank or missing signature is not found", and with the new status the model
  reads "no signature line" as an unusable mention. The rest: the middle status chosen although a
  value is written (test dates, the hypopnea rule, an AHI), or for related information only (a
  suspected diagnosis, a montage list to count, a study only recommended).
- Channels and event count: status found with the right quote but an empty value (11 + 12 cases);
  most likely the JSON-schema constraint (value is a string) stops the model when it starts a bare
  number.
- Test type: "Type IV device" -> unspecified (8 cases), "Type III" -> type II (2). The model sees only
  allowed value names, not their alternative names.

fields.yaml is not edited (it would change v1's instructions and break its cache replay); the fixes
go into the next prompt file.

## Round 2 (2026-12-21): extract-v2.1

Changes: `found` whenever a value is written, even if details around it are missing;
`mentioned_without_value` only for a label or reference whose value is missing; related information,
suspected conditions and planned tests are `not_found`; how to read field descriptions that say a
blank entry "is not found"; values always as quoted text, numbers too, never empty when found;
numbered types matched to the value name containing that number, Roman numerals read carefully.

Run `tune-r2-extract-v2.1`: 103 calls, none failed, 42.7 s per call, on battery (no adapter detected;
36% -> 1%). Recall now 1.00 for channels, event count, comorbid conditions and visit date; test
type 0.57 -> 0.83. Still wrong: 24 spurious "unusable" answers and the ordering physician (recall
0.29).

Analysis (from cached raw replies): all 24 spurious answers have status `mentioned_without_value`
with a quote that contains the value (15 orders with the physician's name, 3 test dates, 3 birth
dates, 3 "suspected" diagnoses that should be not found). The fields.yaml wording "A blank or
missing signature is not found", combined with round 2's rule about such descriptions, made the
model treat a name without a signature as missing. Other misses: hypopnea thresholds written as
">=30%" or "at least 10 seconds" answered not found (3 reports); quotes cut at a line break before
the value; one minutes-to-hours conversion.

## Round 3 (2026-12-23): extract-v2.2

Changes: before choosing `mentioned_without_value`, re-read the quote and answer `found` if text
after the label could be the value; a missing signature does not make a printed name missing;
examples of `not_found` (possible conditions, planned tests); the "is not found" description rule
applies only when nothing follows the label; check that the value is inside the quote and carry it
onto the next line; thresholds written with symbols or words are values. All examples are generic
(checked absent from the generator's templates).

Run `tune-r3-extract-v2.2`: 103 calls, none failed, 46.5 s per call, on mains power. Value F1
0.973 (CI 0.954-0.987), recall 0.905 -> 0.953, case field correct 0.944, not found 1.000.
Spurious "unusable" 24 -> 6 (4 orders with the name still, 1 OCR-garbled birth date, plus one
"suspected" diagnosis now reported as present: a spurious value). Ordering physician recall
0.29 -> 0.76. Unusable detection is still weak: 1 of 8 pairs found; the misses are references to
another record, a deferred interpretation, and a scoring manual cited without numbers.

Note: an audit session ran `pytest -m integration` (two short Ollama calls) while cpap_001 was
being extracted (about 23:51-23:53 IST, 2026-12-23). cpap_001's time (232 s) matches round 2
(230 s); decoding is deterministic, but the effect of concurrent requests was not tested.
