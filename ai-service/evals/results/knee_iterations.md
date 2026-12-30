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

**Selected: v2.** Best dev accuracy and warning precision; v3 was slightly lower on every summary
metric, and the bootstrap intervals of all three overlap. Tuning stopped after v3 as agreed.

**Left as is** (not targeted, or not fixed within two iterations): CONFLICT recall (the model
still prefers the progress note when a referral letter disagrees), UNIT_MISMATCH for therapy in
sessions or months, MENTIONED_NO_VALUE on fields the note does not mention, INJECTION_DETECTED on
copied-forward lines, and a null treatment in a few notes (an x-ray request, a past diagnosis).

**Open issue: example phrases.** Five example phrases in v1–v3 appear word for word in knee notes,
dev and test: "Knee pain is ongoing.", "pain continues despite conservative management",
"conservative care is providing adequate relief", "Chronic right knee pain (M25.561)" and "MRI of
the right knee without contrast". This breaks the rule that prompt examples are made up and
checked against the data. It must be resolved before the knee test run.
