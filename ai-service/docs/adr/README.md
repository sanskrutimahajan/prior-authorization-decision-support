# Architecture decision records

Decisions for ai-service. Each record says where it came from and its status
(Accepted, Proposed or Superseded). Records 001-004 were adapted on 2026-12-25 from the
archived ai-layer project (tag `archive/ai-layer-snapshot`); the review that chose them is
`docs/migration/ai-layer-inventory.md`.

| ADR | Decision | Status |
|---|---|---|
| [001](001-llm-extracts-python-decides.md) | The LLM extracts evidence; Python applies thresholds and logic | Accepted |
| [002](002-abstain-rather-than-guess.md) | Abstain (null / Unclear) rather than guess; false "met" is the main safety metric | Accepted |
| [003](003-frozen-dev-test-split.md) | Dev/test split frozen before any model run; test used once per milestone | Accepted |
| [004](004-targets-and-change-control.md) | Targets written before the test run; regression eval on dev for every change | Accepted (targets, regression eval); Proposed (versioning rules) |
