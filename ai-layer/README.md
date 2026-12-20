# Prior-auth AI layer: documentation readiness

A provider-side tool that checks a patient's chart against a payer's written coverage criteria *before* a
prior-authorization request is submitted, and shows the prior-auth specialist, criterion by criterion,
what the documentation supports, what is missing and what is unclear, each with an exact quote and its
location. It never approves, denies or submits anything; a clinician attests the final answers.

It is a general engine for medical-benefit services (equipment, procedures, imaging): each service and
payer is a versioned **policy pack**, and the engine holds no service-specific code. The first pack is
Medicare CPAP for obstructive sleep apnea (NCD 240.4); the second is Medicare facet joint interventions,
waiting until its LCD text is traced.

> **Status (Nov 2026):** the design is done (26 ADRs, architecture, workflow) and Phase 1 is built: the
> CPAP pack's policy-traced checklist, a 192-case synthetic dataset with a planted answer key, a frozen
> dev/test split, the evaluation metrics and a regex baseline. The pack layout and the CI check that keeps
> service terms out of the engine are in place. **The LLM pipeline is not built yet** (Phase 2). All data is
> synthetic.

## The problem

- Under CMS-0057-F, impacted payers must run a Prior Authorization API from January 1, 2027
  ([CMS fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f)),
  with HL7 Da Vinci CRD, DTR and PAS as the recommended implementation guides.
- For positive airway pressure devices, insufficient documentation accounted for 71.2% of improper payments
  in the 2024 reporting period
  ([CMS compliance tips](https://www.cms.gov/training-education/medicare-learning-networkr-mln/compliance/medicare-provider-compliance-tips/cpap-devices-accessories)).

Documentation gaps are found late, by the payer. This tool finds them early, on the provider side, in the
role the [Da Vinci DTR](https://hl7.org/fhir/us/davinci-dtr/) guide describes, adding LLM extraction for
evidence that sits in narrative notes rather than coded data.

## Who uses it

| User | What they get |
|---|---|
| Prior-auth specialist (primary) | Per-criterion met / missing / unclear with exact evidence, and a list of what to request from the clinician |
| Ordering clinician | A short list of what is missing and why it matters for coverage; attests the final answers |
| Revenue-cycle / UR lead | Queue status, "unclear" and override rates, turnaround |
| AI governance committee | Model card, validation report, monitoring plan (planned, ADR 014) |

Not users: payers, insurer reviewers, patients. No coverage determinations, no clinical advice.

## Architecture

```mermaid
flowchart LR
  subgraph cloud["Microsoft cloud"]
    PA["Power Apps<br/>work queue"]
  end
  subgraph local["Local machine (simulated provider network)"]
    GW["On-premises<br/>data gateway"]
    API["API (FastAPI)<br/>authorize · audit"]
    PG[("Postgres + pgvector<br/>cases · audit · jobs<br/>cache · embeddings")]
    W["Worker<br/>readiness check"]
    FHIR[("HAPI FHIR<br/>synthetic EHR")]
    OL["Ollama<br/>Qwen 2.5 7B"]
    PX["Phoenix<br/>traces"]
    PK["Policy packs<br/>(versioned files)"]
  end
  PA -- "custom connector<br/>Entra token" --> GW --> API
  API --> PG
  W -- "job table" --> PG
  W --> FHIR
  W --> OL
  W --> PX
  PK --> W
```

- **Local inference only.** No third-party LLM provider ever receives patient data (ADR 001).
- **One entry point.** Power Apps reaches the local FastAPI service through a custom connector and the
  on-premises data gateway (ADR 015). The API validates each user's Entra ID token, checks the role
  (specialist or clinician) and logs every view, edit and attestation (ADR 013, 024).
- **Background checks.** The API queues checks in a PostgreSQL job table; the worker runs them, since local
  extraction is slow (ADR 021, 023).
- **Policy packs.** Each pack (`packs/<payer>/<jurisdiction>/<service>/<version>/`) holds the criteria, policy
  snapshots and test data, and is selected by payer + jurisdiction or plan + service code + date of
  service; zero or several matches fail loudly (ADR 017, 018).
- **FHIR R4 in, FHIR out:** patient data is read from a FHIR server; the output is a draft
  QuestionnaireResponse plus a gap list (ADR 010, 012).

Details: [docs/architecture.md](docs/architecture.md).

## How a readiness check works

```mermaid
flowchart TD
  A["1 · Select the policy pack<br/>(payer, jurisdiction, service code, date)"] --> B["2 · Fetch FHIR data<br/>minimum necessary per criterion"]
  B --> C{"Coded data<br/>answers it?"}
  C -- yes --> D["3 · Path A: deterministic query"]
  C -- no --> E["4 · Retrieve relevant note passages"]
  E --> F["5 · Path B: LLM extracts facts as JSON<br/>(values, dates, negation, whose)"]
  F --> G["6 · Grounding: quote must exist in the source<br/>else → unclear"]
  D --> H["7 · Python check types: thresholds, dates, AND/OR<br/>→ met / missing / unclear"]
  G --> H
  H --> I["8 · Draft QuestionnaireResponse + gap list<br/>documentation complete / incomplete"]
```

The design choices that matter:
- **The LLM extracts facts; Python decides.** Thresholds, date ordering and the case AND/OR logic are
  reusable check types, unit-tested with 100% branch coverage; a pack only sets their parameters
  (for CPAP: AHI of 15 or more, at least 2 hours of recording) (ADR 004, 019).
- **Abstain rather than guess.** A wrong "met" makes an incomplete case look ready, so ambiguous, conflicting
  or ungrounded evidence becomes "unclear" and goes to a person (ADR 005).
- **Every criterion traces to a policy sentence.** The checklist stores the exact NCD 240.4 sentence for each
  criterion, checked verbatim against a hashed snapshot of the policy text (ADR 002).

## Case workflow

```mermaid
stateDiagram-v2
  [*] --> Checking: specialist creates case
  Checking --> Drafted: worker finishes
  Checking --> CheckFailed: error or timeout
  CheckFailed --> Checking: retry
  Drafted --> Checking: re-check
  Drafted --> NeedsInfo: request documentation
  NeedsInfo --> Checking: re-check
  Drafted --> ReadyForAttestation: specialist sends on
  ReadyForAttestation --> Attested: clinician attests
  Attested --> [*]
```

A re-check never overwrites an answer a person edited; every edit needs a reason; only a clinician can
attest, and the attestation records a SHA-256 hash of what was attested (ADR 012, 013).
Details: [docs/workflow.md](docs/workflow.md).

## Evaluation

- **Synthetic data with a planted answer key.** 192 cases built from [Synthea](https://github.com/synthetichealth/synthea/wiki/HL7-FHIR)
  patients; each case changes one criterion from a fully documented chart, and the answer key records the
  exact character offsets of the planted evidence (ADR 003).
- **Hard cases by design:** negation ("denies daytime sleepiness"), family history mistaken for the
  patient's, evaluation dated after the sleep test, 3% hypopnea scoring rule, conflicting AHI values,
  messy formatting.
- **Honest scoring:** dev/test split frozen before any pipeline code; test scored once per milestone,
  three runs, bootstrap 95% CIs; every mismatch classified by cause (ADR 008).
- **Baselines:** (a) keyword/regex, (b) LLM only, (c) structured path only, (d) full system.
- **Headline metrics:** false-"met" rate (safety) and recall on "missing" (usefulness).

### Results so far

Baseline (a), keyword/regex, on the dev split (96 synthetic cases, bootstrap 95% CI):

| Metric | Value | 95% CI |
|---|---|---|
| False-"met" rate | 0.176 | 0.126 – 0.225 |
| Recall on "missing" | 0.859 | 0.808 – 0.909 |
| Case complete/incomplete accuracy | 0.729 | 0.635 – 0.812 |

It misses every negation, family-history and evaluation-after-test case: the gap the LLM extraction is
meant to close. Analysis: [phase1-baseline-dev.md](evals/notes/medicare-dme-mac-cpap-v1.1/phase1-baseline-dev.md).
No LLM results exist yet.

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Checklist, synthetic dataset and answer key, frozen split, regex baseline | Built (LCD check and hand spot-check open) |
| 2 | Pack layout and selection, check types, FHIR layer, structured path, retrieval, LLM extraction, grounding, eval harness, Phoenix, facet joint pack | In progress (pack layout and CI check done) |
| 3 | Questionnaire / QuestionnaireResponse, answer origin, attestation, roles, audit | Planned |
| 4 | Docker Compose, Terraform for Azure (validate/plan only), CI evals, governance docs, demo | Planned |
| 5 | Power Apps integration: custom connector, on-premises gateway, Entra app roles, screens | Planned |
| 6 | Optional LangGraph + MCP agent, kept only if an ablation justifies it (ADR 016) | Optional |

## Repository layout

```
config/settings.yaml        model, thresholds, paths (config over code)
prompts/                    versioned prompt files (extract-vN)
config/service-terms.txt    terms the CI check bans from engine code (generality rule 5)
packs/<payer>/<jurisdiction>/<service>/<version>/   policy packs (all service-specific content)
  medicare/dme-mac/cpap/v1.1/
    checklist.json          criteria, each -> exact policy sentence, plus case logic
    policies/               hashed NCD snapshot + manifest.json
    dataset/                cpap-ds-v2: cases, answer keys, frozen split, roster (see its README)
src/priorauth/
  schemas/                  Pydantic contracts: policy, evidence/verdicts, answer key, run metadata
  policy/                   checklist loading
  rules/                    case AND/OR logic (Python, no LLM)
  grounding/                quote-exists-in-source validator
  llm/                      provider interface + reproducible cache key
  patients/ retrieval/ extraction/ casestore/ api/   later phases (empty)
src/priorauth_datagen/      Synthea roster, case generator, split, spot-check sheet (harness-only)
src/priorauth_evals/        metrics (bootstrap CIs) and the regex baseline (harness-only)
data/generated/             raw Synthea output (gitignored), shared by packs
tests/unit, tests/contract  correctness of code and committed data
evals/                      quality measurement, per pack (separate from tests)
docs/adr/                   ADRs 001-026 (index in docs/adr/README.md)
docs/architecture.md        components, readiness check, diagrams
docs/workflow.md            case statuses, roles, rules
docs/phase-plan.md          older Phases 2-5 plan (predates the current spec)
```

## Commands

```bash
uv sync
uv run pytest --cov            # unit + contract tests
uv run ruff check . && uv run mypy
uv run python -m priorauth_evals.run_baseline --split dev
```

## Data and privacy

All patients and documents are synthetic (Synthea plus generated notes) and are still handled as PHI:
logs carry IDs, not patient text, and traces stay local. Planned safeguards, all in the API (ADR 013):
role-based access from Entra app roles, an append-only, hash-chained audit log of every view, edit and
attestation, attestation hashes with attested cases locked, and TLS on every connection, including through
the gateway.
A real deployment would also need the organization's own risk analysis, policies and vendor agreements.

## Not claimed

Real patients, real payers or real prior-auth decisions; clinical validation or clinical accuracy;
production deployment or real users; any metric not produced by the eval harness.
