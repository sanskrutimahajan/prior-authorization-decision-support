# ADR 005: Abstain ("unclear") rather than guess

**Context.** A wrong "met" makes an incomplete case look ready for approval; it is the most harmful error.
A wrong "unclear" only sends work back to the reviewer, who decides anyway.

**Options considered.** (a) Force a met/missing answer. (b) Allow "unclear" and route those to the reviewer.

**Decision.** (b). A criterion becomes "unclear" when evidence is ambiguous or conflicting, when output fails
validation after one repair attempt, on timeout, or when a quote fails the grounding check. "Unclear"
never counts as met in the case logic. A "met" verdict must carry at least one quote (schema-enforced).

**Consequences.** Lower coverage; more cases go to the reviewer. The false-"met" rate is the primary safety
metric, and abstention rate plus accuracy-on-answered are reported so abstention cannot hide poor quality.
