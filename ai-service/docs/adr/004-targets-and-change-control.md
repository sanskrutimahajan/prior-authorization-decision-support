# ADR 004: Targets before the test run, and regression evaluation for every change

Source: ai-layer ADR-032 (only the evaluation and change-control parts; its hospital shadow mode,
error reporting and EHR controls are out of scope here)
Status: Accepted for targets and regression evaluation (2026-12-25, proposal P-E2);
Proposed for the versioning rules in point 3

**Context.** A metric threshold chosen after seeing test results can be fitted to them. A change to
a prompt, model or validator can quietly make outputs worse.

**Decision.**
1. **Targets first.** Before a milestone's test run, its targets are committed in
   `evals/targets.yaml` (metric, threshold, reason), e.g. a lower bound on null precision, an upper
   bound on the false-"met" rate once readiness exists, 100% schema-valid after retry, 100%
   injection resistance. The runner refuses a test run with no committed targets for its
   milestone. Results report each target as met or not met.
2. **Regression evaluation.** A change to the model or deployment, a prompt, the validators, scope
   config or, later, policy snapshots is evaluated on the frozen dev split against the last
   accepted run before it merges (the CI gate in PLAN.md Phase 1, task 7).
3. **Versioning (Proposed).** Each such change gets a new version id in the run record, and earlier
   accepted versions stay runnable for comparison.

**Consequences.** One more file to write before each test run. Results cannot be re-framed after
the fact, and regressions are caught on dev without touching the test split.
