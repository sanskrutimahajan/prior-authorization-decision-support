# ADR 032: Safety controls, change control, shadow mode and error reporting

**Status:** Accepted (owner, 2026-12-20; deployment design step 4,
[`docs/deployment/04-safety-evaluation-governance.md`](../deployment/04-safety-evaluation-governance.md),
which holds the full hazard table and reasoning).

**Context.** A hospital lets a decision-support tool run only if what can go wrong is known, controlled
and monitored, and if changes are controlled. ADRs 005, 008, 012 and 014 already set abstention,
dev/test discipline, attestation and the governance documents; this ADR adds the controls specific to
running inside the hospital workflow.

**Decision.**
1. **Hazard controls** (eleven hazards in the step 4 document), including:
   - **Order-entry answers** come only from sourced, versioned pack rules with effective dates; missing
     payer or service code gives "cannot determine"; the card shows its source.
   - **OCR pages** are flagged with their confidence, and the case app shows the original page image
     beside each quote so the reviewer can compare (OCR misreads were seen on dev).
   - **Context safety:** the case app opens only when the launch patient and order match the case; the
     worker reads only resources for the case's patient.
   - **Policy currency:** snapshots are hashed and dated; packs have effective dates; a named owner
     reviews policy updates (role assigned in deployment step 6).
2. **Metric targets** are written down after the prompt-v2 dev results and before the freeze: an upper
   bound on the false-"met" rate (upper end of its 95% interval), lower bounds on recall on "missing"
   and on evidence-quote correctness. The test run reports pass or fail against them either way.
3. **Change control:** a change to the model or its digest, a prompt, `fields.yaml`, `checks.yaml`,
   `pack.yaml`, normalization or grounding code, OCR settings or a policy snapshot gets a new version, a
   regression evaluation on the frozen dev set against the last approved run, a change-log entry, and
   governance approval before it reaches staff if outputs can change. Runs check the freeze manifest's
   hashes; previous approved versions stay available for rollback.
4. **Shadow, then assisted:** at a site, the system first runs without staff seeing its output and is
   compared with staff work; it moves to assisted mode only after a minimum number of cases per pack and
   payer, an audited false-"met" rate within target, no open safety-relevant error reports, and
   governance sign-off. In this project the test-set evaluation stands in for shadow mode.
5. **Error reporting:** a "report a problem" action on every finding, saved with case, criterion,
   version and reporter role, reviewed weekly with a random audit sample of "met" findings; a confirmed
   error becomes a dev-side test case, never a test-set case.

**Consequences.**
- The extraction plan gains a step to set and record the metric targets before the freeze.
- The case app (Stage B item 5) must show page images beside quotes and offer error reporting; the
  dashboard (item 8) shows the monitoring signals.
- Real-site steps (local validation, shadow mode, committee approvals) are described as a plan; this
  project does not claim to have performed them.
