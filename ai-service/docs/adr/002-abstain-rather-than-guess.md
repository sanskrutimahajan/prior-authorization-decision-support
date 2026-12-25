# ADR 002: Abstain rather than guess

Source: ai-layer ADR-005
Status: Accepted (2026-12-25)

**Context.** A wrong "met" makes an incomplete request look ready; it is the most harmful error.
A wrong "unknown" only sends the item back to the reviewer, who decides anyway.

**Options.** (a) Force a yes/no answer for every field. (b) Allow unknown, and route it to the
reviewer.

**Decision.** (b). A field is null with an empty quote when the note does not state it, states it
only vaguely, in another unit, as a range, or in conflicting ways; the warning codes CONFLICT,
UNIT_MISMATCH, RANGE_STATED and MENTIONED_NO_VALUE say which. Output that fails validation after
one retry becomes `needs_manual_entry`. In the readiness engine a null, rejected or flagged value
never counts as Met (PLAN.md Phase 2, task 6).

**Consequences.** Lower coverage; more items go to the reviewer. The false-"met" rate is the main
safety metric once readiness exists. Null precision and recall are reported next to accuracy so
abstaining cannot hide poor extraction, and abstaining too often shows up as low null precision.
