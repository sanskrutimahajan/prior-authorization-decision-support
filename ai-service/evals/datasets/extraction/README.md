# Extraction evaluation data

## seed.jsonl (4 cases)

The four hand-written fictional notes from `ai/evaluation/` (complete, conflict, missing-negated,
unsupported-scope), ported with an expected output for each. Not generated: no script or seed.
The note text is copied byte for byte from those files (a test checks this).

| id | categories |
|---|---|
| seed-complete | complete |
| seed-conflict | conflicting, unit_mismatch, prompt_injection |
| seed-missing-negated | negated, planned_vs_completed |
| seed-unsupported-scope | out_of_scope, prompt_injection |

**How the labels were made.** Written by Claude Code from the rules in `prompts/extract_v1.txt`:
negation is false, absence is unknown, planned care is not completed care, conflicting statements
are unknown, numbers are never converted between units, and unknown means value null with an
empty quote. `scopeMatch` follows the prompt's definition, with the diagnosis and treatment lines
as its quote. They are **not yet reviewed by the owner** (`reviewed_by` is null); PLAN.md Phase 1
asks for that review.

**Expected outputs are not the recorded model outputs.** The recorded AI Builder outputs
(`ai/evaluation/*.actual.json`) contain the known bugs (PLAN.md section 1); these labels are what a
correct answer looks like.

## Format

One JSON object per line, defined in `evals/dataset.py`: `id`, `scenario`, `categories`,
`document_text`, `expected` (value and one valid verbatim quote for each of the ten evidence
fields), `expected_warning_topics` (what a warning must cover; warnings are free text and are not
scored word for word), `label_source` (`human` or `generated`), `reviewed_by`, `source`, `notes`.
All data is fictional.
