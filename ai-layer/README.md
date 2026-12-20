# Prior-auth AI layer: documentation readiness

A provider-side decision-support tool for hospital authorization staff. For an outpatient order it reports
whether the payer requires prior authorization or only documentation, checks the chart (including scanned
outside records) against the payer's written coverage criteria, and shows, criterion by criterion, what
the documentation supports, what is missing and what is unclear, each with an exact quote and its
location. It never approves, denies or submits anything: a person reviews and approves every output, and a
clinician attests the final answers. Intended use, users and scope:
[docs/deployment/01-intended-use.md](docs/deployment/01-intended-use.md).

It is a general engine for medical-benefit services (equipment, procedures, imaging): each service and
payer is a versioned **policy pack**, and the engine holds no service-specific code. The first pack is
CPAP for obstructive sleep apnea against Medicare's coverage criteria (NCD 240.4); the second is Medicare
facet joint interventions, waiting until its LCD text is traced.

> **Status (Dec 2026):** built and tested: the CPAP pack's policy-traced checklist; synthetic cases with a
> planted answer key (192 cases, frozen dev/test split), rendered as 875 PDFs including scanned faxes;
> ingestion with OCR; local-LLM extraction in which every value carries a grounded quote; a field-level
> evaluator and regex baselines. **In progress:** the dev evaluation of the LLM, then the rule checks, gap
> list and one test-split run. **Being designed:** how it runs inside a hospital (EHR-launched app, check at
> order entry; [docs/deployment/](docs/deployment/)). All data is synthetic.

## The problem

- Under CMS-0057-F, impacted payers must run a Prior Authorization API from January 1, 2027
  ([CMS fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f)),
  with HL7 Da Vinci CRD, DTR and PAS as the recommended implementation guides.
- For positive airway pressure devices, insufficient documentation accounted for 71.2% of improper payments
  in the 2024 reporting period
  ([CMS compliance tips](https://www.cms.gov/training-education/medicare-learning-networkr-mln/compliance/medicare-provider-compliance-tips/cpap-devices-accessories)).
- Whether a request needs prior authorization depends on the payer. Original Medicare does not require it
  for CPAP (E0601 is not on the
  [DMEPOS Required Prior Authorization List](https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/dmepos/downloads/dmepos_pa_required-prior-authorization-list.pdf),
  updated 2026-07-29), but the documentation must still meet the coverage criteria; Medicare Advantage plans
  must follow the same national and local coverage determinations, using internal criteria only where
  these are not fully established ([CMS-4201-F](https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f));
  facet joint interventions need prior authorization in Original Medicare hospital outpatient departments
  since 2023-07-01
  ([CMS](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services)).

Documentation gaps are found late, by the payer. This tool finds them early, on the provider side, in the
role the [Da Vinci DTR](https://hl7.org/fhir/us/davinci-dtr/) guide describes, adding LLM extraction for
evidence that sits in narrative notes rather than coded data.

## Who uses it

| User | What they get |
|---|---|
| Authorization specialist (primary, usually non-clinical) | Whether auth is needed; per-criterion met / missing / unclear with exact evidence; what to request; a draft package to approve |
| Utilization review nurse | The same view, focused on clinical gaps, requests for more information and denials |
| Ordering clinician | A short list of what is missing and why it matters for coverage; attests the final answers |
| Authorization team lead | Queue status and KPIs (Power Apps dashboard) |
| AI governance committee | Model card, validation report, monitoring plan (planned, ADR 014) |

## Where it fits in the hospital's prior-authorization process

| Step in the hospital | This project |
|---|---|
| 1. Is prior authorization required? (at order entry) | **In scope:** a check at order entry from versioned, sourced payer rules (design, ADR 029) |
| 2. Eligibility (X12 270/271) | Out of scope; coverage is read from the EHR |
| 3. Gather documentation, check it against criteria | **The core:** extraction with citations (built), rule checks and gap list (in progress) |
| 4. Submission (X12 278, PAS, portal, fax) | A draft package for a person to approve; the tool never sends anything (ADR 009) |
| 5. Payer review and decision | Out of scope: provider-side tool |
| 6. Tracking, requests for more information | Case status, deadlines and re-check after new documents (design) |
| 7. Denials and appeals | Out of scope for v1 (appeal drafting only with an evaluation plan) |
| Inpatient admissions, concurrent review | Out of scope for v1 |

Not users: payers, insurer reviewers, patients. No coverage determinations, no clinical advice.

## Architecture

How it runs in a hospital (design: [docs/deployment/](docs/deployment/), ADRs 029, 030). In this project the
EHR is a HAPI FHIR server with a SMART launch simulator and synthetic patients.

```mermaid
flowchart LR
  subgraph ehr["EHR (simulated)"]
    ORD["Order entry"]
    WQ["Work queue"]
    FS[("FHIR R4 data")]
  end
  subgraph local["Hospital network"]
    CDS["Order-entry check<br/>(lookup, no LLM)"]
    APP["Case app<br/>(SMART launch)"]
    API["API (FastAPI)<br/>authorize · audit"]
    W["Worker<br/>readiness check"]
    PG[("Postgres<br/>cases · audit · jobs")]
    OL["Ollama<br/>Qwen 2.5 7B"]
    PK["Policy packs"]
  end
  PA["Power Apps<br/>queue + KPI dashboard"]
  ORD -- "order-sign" --> CDS --> PK
  FS -- "new order" --> API
  WQ -- "launch" --> APP --> API --> PG
  W --> PG
  W -- "reads + write-back" --> FS
  W --> OL
  PK --> W
  PA -- "connector + gateway<br/>(read-only)" --> API
```

- **Local inference only.** No third-party LLM provider ever receives patient data (ADR 001).
- **Order entry:** when an order is signed, a fast rules lookup answers "prior authorization / documentation
  only / not required" with its source; it never blocks signing (ADR 029, 030).
- **Background check, one case per order:** the documentation check runs when the order is saved, so results
  are ready when the specialist opens the case; results are written back to the EHR (ADR 030).
- **One entry point.** The case app and the Power Apps dashboard both go through the API, which checks the
  user's role and logs every view, edit and attestation (ADR 013); Power Apps reads through a custom
  connector and the on-premises gateway (ADR 015).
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

| Stage | Scope | Status |
|---|---|---|
| Policy and data | CPAP checklist traced to NCD 240.4, synthetic cases with planted answer key, 875 PDFs (some scanned), frozen dev/test split | Built (LCD L33718 check and hand spot-check open) |
| Extraction (Stage A) | OCR ingestion, local-LLM extraction with grounded quotes, field evaluator, regex baselines | Built |
| | Dev evaluation, prompt tuning, rule checks, gap list, metric targets, one test-split run | In progress |
| Hospital deployment design | Intended use, workflow and integration, data contracts, safety and governance, security, pilot and rollout ([docs/deployment/](docs/deployment/), ADRs 029-034) | Done (design) |
| Hospital deployment build (Stage B) | Requirement lookup, FHIR data in the simulated EHR, case API and worker, write-back, EHR-launched case app, order-entry check, statuses and deadlines, Power Apps dashboard, structured data and Questionnaire, packaging and governance documents, end-to-end demonstration, rollout playbook | Planned ([plan](docs/plan-extraction-stage.md)) |
| Second pack | Facet joint interventions (Original Medicare hospital outpatient prior authorization) | Waiting for its LCD text to be traced |
| Optional | LangGraph + MCP agent, only if an ablation justifies it (ADR 016) | Optional |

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
docs/adr/                   ADRs 001-034 (index in docs/adr/README.md)
docs/deployment/            hospital-deployment design, steps 1-6 (intended use to pilot and rollout)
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
