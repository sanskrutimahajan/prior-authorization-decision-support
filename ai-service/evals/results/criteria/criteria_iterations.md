# Criteria prompt iterations (dev only)

Dev policies only (`evals/datasets/criteria/splits.json`): Payer A/B/C lumbar ESI and Payer A/B
knee MRI, 22 labelled criteria, 6 with a qualifier. gpt-4.1-mini (regional Standard, East US 2),
temperature 0, seed 42. These are tuning numbers; reported results come from the test policies in
Task 7.

| prompt | precision | recall | threshold | citation | OR group | qualifier captured | cost |
|---|---|---|---|---|---|---|---|
| criteria_v1 | 1.0 (22/22) | 1.0 (22/22) | 1.0 (9/9) | 1.0 (22/22) | 1.0 (22/22) | 0.5 (3/6) | $0.006098 |
| criteria_v2 | 1.0 (22/22) | 1.0 (22/22) | 1.0 (9/9) | 1.0 (22/22) | 1.0 (22/22) | 1.0 (6/6) | $0.006329 |

Result files: `2026-12-29_criteria_v1_gpt-4.1-mini_dev.json` / `.md` and
`2026-12-29_criteria_v2_gpt-4.1-mini_dev.json` / `.md`.

## v1 to v2: the qualifier instruction only

v1 asked for a qualifier "when the requirement names which kind counts or how recent it must be".
It missed A1 "for the current episode", A2 "anti-inflammatory or neuropathic" and C2
"prescription", and copied the whole sentence for C1 (counted as captured because the check is
"contains").

v2 says a qualifier is the few narrowing words, never the whole quote, lists the kinds of narrowing
(which kind, who, how recent, which episode, matching the findings) with invented examples
("topical", "board-certified", "within the last 2 years", "for this injury", none of which appear
in any stored policy), and says words that only restate that treatment did not help are not a
qualifier.

v2 captured all six labelled qualifiers, each as a short phrase. It also gave qualifiers to four
criteria with none labelled; these are not scored:
- Payer A lumbar ESI imagingAvailable: "lumbar spine (MRI or CT)"
- Payer B lumbar ESI physicalTherapyWeeks: "without adequate relief" (the B1 wording the owner
  chose not to model; the v2 instruction against it did not stop it)
- Payer A knee MRI internalDerangementExamFinding: "for example joint line tenderness, effusion or
  a positive McMurray test" (examples, not a narrowing)
- Payer A knee MRI physicalTherapyWeeks: "or a supervised home exercise program" (widens rather
  than narrows)

Nothing else changed: same criteria, thresholds, citations and OR groups, no dropped entries, no
retries. Decision: v2 becomes the default (`CRITERIA_PROMPT_VERSION`). No further tuning on dev.
