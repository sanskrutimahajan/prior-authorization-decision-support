# ADR 019: Rules expressed as reusable check types

**Context.** ADR 004 puts thresholds, dates and AND/OR logic in Python. Writing one function per
criterion would put service knowledge back into code (against ADR 017) and make each new pack a coding
task.

**Options considered.** (a) One Python function per criterion. (b) A general rules language or engine
(for example CQL for all logic). (c) A small set of general check types, each a tested Python function,
parameterised from the pack.

**Decision.** (c). A criterion names a check type and its parameters; the engine evaluates it on the
extracted facts. Starting set, derived from the CPAP and home oxygen policies:

| Check type | CPAP example |
|---|---|
| Number vs threshold | AHI of 15 or more |
| Date order or window | Evaluation before the sleep test |
| Condition documented | Hypertension on the problem list |
| Category match | Test type is lab PSG or home Type II/III/IV |
| Who performed or ordered | Test ordered by the treating practitioner |
| AND / OR combination | AHI 5 to 14 and (symptom or condition) |

The final set is confirmed after the facet joint criteria are traced (ADR 020). A new check type must be
general and usable by any pack. Check types keep 100% branch coverage.

**Consequences.** New packs are configuration, not code. Some criteria may need a new general type, which
is an engine change and is logged under ADR 017's rule.
