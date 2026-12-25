# ADR 001: The LLM extracts evidence; Python applies thresholds and logic

Source: ai-layer ADR-004
Status: Accepted (2026-12-25)

**Context.** One prompt that answers "is this case ready?" is quick to build, but its failures
cannot be traced, and language models are unreliable at arithmetic, unit handling and boolean
logic. A reviewer needs to see why a criterion was met.

**Options.** (a) One end-to-end prompt. (b) One prompt per criterion returning a verdict.
(c) The model returns structured evidence (value plus verbatim quote per field); Python decides.

**Decision.** (c). The model finds and quotes evidence (`prompts/extract_v2.txt`, schema in
`app/schemas/evidence.py`). Validators (`app/extraction/validators.py`) enforce the quote and unit
rules. Scope matching is Python (`app/extraction/scope.py`). Thresholds, Met/Missing and readiness
are Python in `app/readiness/` (PLAN.md Phase 2, task 6), with thresholds stored in the versioned
rules, not in prompts.

**Consequences.** More code than one prompt. In return, each failure is attributable (extraction,
validation, scope, or rule), the logic is unit-tested, and a policy change never needs a prompt
change. Evaluation scores raw model output and post-validation output separately so the two layers
are measured apart.
