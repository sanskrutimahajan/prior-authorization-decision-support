# CMS L39240 criteria extraction, for human review

One run of `criteria_v2` × gpt-4.1-mini on 2026-12-29: payer CMS, lumbar ESI, diagnosis "lumbar
radiculopathy", as of 2026-12-29 (LCD L39240, effective 2026-04-16). Output:
`2026-12-29_criteria_v2_gpt-4.1-mini_cms-L39240.json`. One call, no retry, 2,275 + 524 tokens,
$0.001923. CMS has no labels yet, so this is reviewed by hand, not scored, and the prompt was not
tuned on it.

Retrieved: 10 chunks, nine from Covered Indications and Limitations item 7.

## Kept

| name | type | qualifier | cited chunk |
|---|---|---|---|
| imagingAvailable | boolean | (removed by validation) | covered-indications:1 |
| conservativeTreatmentFailed | boolean | "inability to tolerate noninvasive conservative care or medical documentation of failure to respond to four (4) weeks of noninvasive conservative care" | covered-indications:1 |
| functionalLimitation | boolean | "Radiculopathy, radicular pain and/or neurogenic claudication is severe enough to greatly impact quality of life or function" | covered-indications:1 |
| unmapped: active rehabilitation or exercise program | | | covered-indications:9 |

Every quote is verbatim in its chunk (validated).

## Dropped by validation

- `threshold_not_in_quote` (symptomsDurationMonths): the model converted "at least four (4) weeks"
  to 1 month, against the prompt's "never convert units". The 4-week pain duration, a real CMS
  requirement, is therefore missing from the output. The name `symptomsDurationMonths` likely
  invites the conversion.
- `qualifier_not_in_quote` (imagingAvailable): the qualifier was the name's description from the
  prompt, not words of the quote; the qualifier was removed, the criterion kept.

## Open points (owner decision 2026-12-29: record, do not tune on CMS)

For the CMS labels in Task 7:
1. Duration lost to unit conversion: decide how a weeks-stated symptom duration is named (the
   lumbar name is `symptomsDurationMonths`; units are never converted).
2. Qualifiers on long sentences are whole clauses, despite v2's "few words" instruction.
3. One sentence holds several requirements: pain duration, failed conservative care, and an
   exception ("acute herpes zoster refractory to conservative management where a four (4) week
   wait is not required"), a candidate known gap like B3 and K3.
4. The objective pain scale required at baseline sits inside the functionalLimitation citation; it
   could be its own unmapped requirement.

Left out by the prompt's rules, as intended: image guidance, contrast, sedation, repeat-injection
rules and session limits (how the procedure is performed or repeated, not patient criteria).
