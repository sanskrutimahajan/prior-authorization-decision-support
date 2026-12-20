# ADR 008: Dev/test split fixed before any building

**Context.** With a small synthetic dataset it is easy to tune prompts against the cases that are reported.

**Options considered.** (a) One pool, reuse freely. (b) Cross-validation. (c) Fixed dev/test split frozen
before pipeline code exists.

**Decision.** (c). The split is created with the generator and frozen (case IDs and a hash committed in
the pack's `dataset/` folder, e.g. `packs/medicare/dme-mac/cpap/v1.1/dataset/split-v2.json`). Iteration happens on dev only. The test set is scored once per milestone, three runs, with
bootstrap 95% CIs.

**Consequences.** Fewer cases to iterate on. Test numbers are honest estimates for this synthetic
distribution. A changed generator means a new dataset version and a new split, never a silent edit.
