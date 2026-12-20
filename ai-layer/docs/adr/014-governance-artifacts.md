# ADR 014: Governance artifacts in the repo

**Context.** Hospitals adopting AI tools are expected to govern them: the
[Joint Commission and CHAI guidance on the Responsible Use of AI in Healthcare (2025)](https://digitalassets.jointcommission.org/api/public/content/dcfcf4f1a0cc45cdb526b3cb034c68c2)
covers governance, privacy and transparency, data security, ongoing quality monitoring, voluntary reporting
of AI safety events, risk and bias assessment, and education. It recommends testing tools on local data
and validating them regularly, and its definition of health AI includes prior authorization.

**Options considered.** (a) README only. (b) The documents an AI governance committee reviews.

**Decision.** (b). Three documents in `docs/governance/`, updated each milestone:
- Model card: intended use (administrative documentation support for prior-auth staff); out-of-scope uses
  (coverage decisions, clinical advice, autonomous submission); model and version; data; limitations;
  headline results.
- Validation report: test-set results with CIs, per-criterion results, results by Synthea age band and sex
  (labelled synthetic), error categories, and what local validation at a real site would need.
- Monitoring plan: production metrics a site would track (override rate per criterion, "unclear" rate,
  share of answers per extraction path, latency, parse failures), alert thresholds, error and near-miss
  reporting, and who reviews them.

**Consequences.** Documentation effort each milestone. Results by age band and sex describe the synthetic
data only and say nothing about real-population bias.

## Amendment (2026-12-20, deployment design step 4; see ADR 032)

Two documents join the governance set in `docs/governance/`: the intended-use statement (from
[`docs/deployment/01-intended-use.md`](../deployment/01-intended-use.md)) and the change log (every change
that can alter outputs, with its regression results and approval, per ADR 032). The monitoring plan adds
the audited false-"met" rate (weekly random sample of "met" findings), the "cannot determine" rate of the
order-entry check, OCR share and confidence, and staff error reports.
