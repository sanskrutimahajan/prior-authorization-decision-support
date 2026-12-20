# ADR 008: Dev/test split fixed before any building

**Context.** With a small synthetic dataset it is easy to tune prompts against the cases that are reported.

**Options considered.** (a) One pool, reuse freely. (b) Cross-validation. (c) Fixed dev/test split frozen
before pipeline code exists.

**Decision.** (c). The split is created with the generator and frozen (case IDs and a hash committed in
the pack's `dataset/` folder, e.g. `packs/medicare/dme-mac/cpap/v1.1/dataset/split-v2.json`). Iteration happens on dev only. The test set is scored once per milestone, three runs, with
bootstrap 95% CIs.

**Consequences.** Fewer cases to iterate on. Test numbers are honest estimates for this synthetic
distribution. A changed generator means a new dataset version and a new split, never a silent edit.

## Amendment (2026-12-20, owner-approved; plan decision 8)

**What changed.** The decision above says the test set is scored "three runs". Extraction now decodes
deterministically (temperature 0, fixed seed, recorded model digest), so three runs of the same
configuration are expected to give identical outputs and add no information while tripling model time
(about 3.4 hours per test run on this laptop).

**Amended decision.** The test split is scored once per milestone in a single run, preceded by a
determinism check: 10 test cases are run twice with the response cache disabled and their outputs
compared. If any output differs, the full test run is repeated three times and the spread is reported,
as originally decided. Bootstrap 95% intervals over cases are reported either way.

**Consequences.** Reported test numbers carry sampling uncertainty (bootstrap) but no run-to-run
variance unless the determinism check fails; the check's result is saved with the test results.
