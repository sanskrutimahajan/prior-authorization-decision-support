# ADR 003: Dev/test split frozen before any model run

Source: ai-layer ADR-008 (including its 2026-12-20 amendment)
Status: Accepted (2026-12-25; implemented in `evals/splits.py`)

**Context.** With a small synthetic dataset it is easy to tune prompts against the cases that get
reported, and to change labels without noticing.

**Options.** (a) One pool, reused freely. (b) Cross-validation. (c) A fixed dev/test split, frozen
before any model is run, with the test split used once per milestone.

**Decision.** (c). The generator assigns a stratified 100 dev / 50 test split (seed 42). On
2026-12-25, before any model run, `evals/splits.py` froze it: `generated.split.json` holds the
freeze date, generator and seed, the dataset SHA-256, and per split the ids, a label SHA-256 and a
note-text SHA-256. Re-freezing needs `--force`. A contract test fails if the dataset changes. A
test-split run needs `--milestone`; each milestone uses the test split once and is recorded in
`generated.test-runs.jsonl`. Prompt iteration uses dev only.

From the amendment: model calls run at temperature 0 with a recorded model identity, so a test run
is a single run, preceded by a determinism check (10 test cases run twice with the response cache
off). If outputs differ, the test run is repeated three times and the spread reported. Bootstrap
95% intervals over cases are reported either way.

**Consequences.** Fewer cases to iterate on. Test numbers are honest estimates for this synthetic
distribution. A changed generator means a new dataset version and a new freeze, never a silent edit.
