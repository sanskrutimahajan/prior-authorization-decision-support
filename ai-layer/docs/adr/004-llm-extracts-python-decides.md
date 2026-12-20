# ADR 004: The LLM extracts evidence; Python applies thresholds, dates and logic

**Context.** A single end-to-end prompt ("is this case complete?") is quick to build but its failures
cannot be localised, and a 7B model is unreliable at arithmetic, date comparison and boolean logic.

**Options considered.** (a) One end-to-end prompt. (b) LLM per criterion returning a verdict.
(c) LLM per criterion returning structured evidence (values, dates, quotes with offsets); Python decides.

**Decision.** (c). The model's job is to find and quote evidence. Thresholds (AHI >= 15, 5 to 14),
date ordering (evaluation before test), the 2-hour rule and the case AND/OR logic are Python in
`priorauth.rules`, with full branch coverage required in CI.

**Consequences.** More code than one prompt. In exchange, failures are attributable (retrieval miss,
extraction error, logic error), logic is unit-testable, and thresholds live in the checklist, not prompts.
