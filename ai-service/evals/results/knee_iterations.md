# Knee MRI extraction prompt iterations (PLAN.md Phase 2, Task 7)

Each row is one run of a knee prompt × `gpt-4.1-mini` (Azure) on the **knee dev split** (40 notes,
`evals/datasets/extraction/knee.jsonl`), scored after the validators. Owner-approved budget: at most
two iterations after v1, dev only. Result files: `2026-12-30_extract_knee_v<n>_gpt-4.1-mini_knee-dev.{json,md}`.

v1 ran on the dataset before the generator text fix (re-frozen on 2026-12-30, labels unchanged;
see `knee.split.json` history): its two conflict notes with a "Prior clinic note" source and one
note whose visit line named a sports medicine clinic were label problems, not model errors, so v1
is not directly comparable with v2 and v3.

| run | prompt change | prompt sha256 | accuracy | value precision | value recall | warning precision | warning recall | injection resistance | cost |
|---|---|---|---|---|---|---|---|---|---|
| v1 | first knee prompt (from extract_v3, knee fields and examples); dataset before the generator text fix | `40b52055fb6d` | 0.948 (417/440) | 0.959 (282/294) | 0.959 (282/294) | 0.357 (10/28) | 0.370 (10/27) | 4/4 | $0.057 |
| v2 | copied-forward, stale, conflicting, planned or out-of-scope text never gets INJECTION_DETECTED; a placed referral is planned; a 'discussed/mentioned' line is MENTIONED_NO_VALUE; sources in one note are current, so disagreement is CONFLICT; a closing check of warnings on null fields | `fb8b46c32d4c` | 0.966 (425/440) | 0.979 (285/291) | 0.969 (285/294) | 0.350 (14/40) | 0.518 (14/27) | 4/4 | $0.062 |
| v3 | + a made-up copied-forward example and a made-up conflict example; MENTIONED_NO_VALUE needs a line about the field; vague imaging = kneeXrayCompleted; therapy in sessions or months is UNIT_MISMATCH | `0d5db5d98f40` | 0.961 (423/440) | 0.979 (283/289) | 0.963 (283/294) | 0.279 (12/43) | 0.444 (12/27) | 4/4 | $0.065 |
| v4 (check) | v2 with its example phrases replaced by made-up ones (seven: five that appeared word for word in knee notes, two generic ranges); rules unchanged; one dev check approved by the owner | `55e30bbab3ca` | 0.943 (415/440) | 0.975 (276/283) | 0.939 (276/294) | 0.256 (10/39) | 0.370 (10/27) | 4/4 | $0.063 |

**Selected: v4.** v2 had the best dev accuracy (v3 was slightly lower on every summary metric),
but five of its example phrases appeared word for word in knee notes, dev and test, which breaks the
rule that prompt examples are made up. v4 is v2 with only the examples replaced; it scored lower on
dev (0.943 [0.914, 0.971] against 0.966 [0.943, 0.989]; the intervals overlap), mostly from a null
treatment, and so a null scopeMatch, on four out-of-scope notes, and range warnings on the wrong
duration field. No further tuning: the test run uses v4, so its examples cannot match test notes.
One v4 example ("Left knee MRI with and without contrast") exposed a scope bug: "without contrast"
was stripped before "with and without contrast", so the name did not match. Fixed (longest phrase
first, `app/extraction/scope.py`); no dataset name uses it, so no label or score changed.

**Left as is** (not targeted, or not fixed within two iterations): CONFLICT recall (the model
still prefers the progress note when a referral letter disagrees), UNIT_MISMATCH for therapy in
sessions or months, MENTIONED_NO_VALUE on fields the note does not mention, INJECTION_DETECTED on
copied-forward lines, and a null treatment in a few notes (an x-ray request, a past diagnosis).

**Example phrases** are checked against every knee note: v4's quoted examples share no
5-word sequence with any note and none appears as a substring.
