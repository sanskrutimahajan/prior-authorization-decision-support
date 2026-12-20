# Deployment design, step 2: workflow and integration

Status: **approved by the owner, 2026-12-20**, with recommended decisions 1-3 (recorded in ADR 030;
architecture, workflow, README and the plan's Stage B updated). Builds on step 1 (approved): cases are worked in an
EHR-launched app, a requirement check runs at order entry, Power Apps is the team dashboard (ADR 029).
Each decision lists the reason and the alternatives rejected. Items marked **to verify** are standards
or tool behaviour not yet confirmed from a primary source; they are checked before that part is built,
and each has a fallback.

## 1. The end-to-end workflow

| # | Moment | Who | What the system does |
|---|---|---|---|
| 1 | Clinician signs an outpatient order | Clinician | The order-entry check returns a card: prior authorization required / documentation only / not required, for this payer and service, with the policy source and a link to open the case |
| 2 | Order saved | (automatic) | A case is created for the order and the documentation check runs in the background |
| 3 | Check finishes | (automatic) | Results are written back to the EHR as a work item and a summary document; the case appears in the authorization queue |
| 4 | Specialist opens the work item | Authorization specialist | The case app opens in the patient's and order's context: criteria with met / missing / unclear and quotes, the gap list, the draft answers |
| 5 | Gaps found | Specialist, clinician, UR nurse | Specialist requests documentation; the clinician adds it to the chart; the check re-runs on the new documents |
| 6 | Ready | Clinician | Clinician attests the answers (ADR 012) |
| 7 | Package | Specialist | The system assembles a draft package (answers, summary, selected documents); the specialist sends it through the hospital's existing channel and records date, channel and payer reference |
| 8 | Payer response | Specialist | Specialist records the outcome: approved (with authorization number, units, validity dates), pended for more information (back to step 5 with the payer's request), or denied (recorded; appeals out of v1) |
| 9 | Throughout | Team lead | Queue, deadlines and KPIs on the Power Apps dashboard |

```mermaid
sequenceDiagram
  participant C as Clinician (EHR)
  participant H as Order-entry check (CDS Hooks)
  participant E as EHR / FHIR server
  participant A as API + worker
  participant S as Specialist (case app)
  C->>H: order-sign (patient, draft order, coverage)
  H-->>C: card: auth required / documentation only / not required + open-case link
  C->>E: order signed and saved
  E->>A: new order notification
  A->>E: minimum-necessary FHIR reads (patient, coverage, order, documents)
  A->>A: ingest, extract, check criteria
  A->>E: write back work item + summary document
  S->>A: open case (SMART launch from the work item)
  S->>A: request documents / attest / assemble package
  S->>A: record submission and payer response
```

## 2. Target components

```mermaid
flowchart LR
  subgraph ehr["EHR (in this project: HAPI FHIR + SMART launcher, synthetic data)"]
    ORD["Order entry"]
    WQ["Work queue"]
    FS[("FHIR R4 data")]
  end
  subgraph local["Hospital network"]
    CDS["Order-entry check<br/>CDS Hooks service<br/>(lookup only, no LLM)"]
    APP["Case app<br/>(SMART launch)"]
    API["API (FastAPI)<br/>authorize · audit · cases"]
    W["Worker<br/>readiness check"]
    PG[("PostgreSQL<br/>cases · audit · jobs")]
    OL["Ollama<br/>Qwen 2.5 7B"]
    PX["Phoenix<br/>traces"]
    PK["Policy packs"]
  end
  subgraph cloud["Microsoft cloud"]
    PA["Power Apps<br/>queue + KPI dashboard"]
  end
  ORD -- "order-sign" --> CDS
  CDS --> PK
  FS -- "new order" --> API
  WQ -- "launch" --> APP --> API
  API --> PG
  W --> PG
  W -- "FHIR reads" --> FS
  W -- "write-back" --> FS
  W --> OL
  W --> PX
  PK --> W
  PA -- "connector + gateway (read-only)" --> API
```

## 3. Decisions

### D2.1 The order-entry check is a lookup only

- **Decision:** a CDS Hooks service on the `order-sign` hook, which fires immediately before an order
  is signed ([CDS Hooks v2.0.1](https://cds-hooks.hl7.org/)). It reads the payer from the patient's
  coverage and the service code from the draft order, looks up the matching pack (ADR 018), and returns
  one card: prior authorization required, documentation only, or not required, with the policy source.
  The card links to the case app with link type `smart`, which tells the EHR to add SMART launch
  parameters ([CDS Hooks specification](https://cds-hooks.org/specification/current/)). No LLM and no
  document reading in this path.
- **Reason:** the hook sits in front of a clinician signing an order, so it must be fast and must never
  block signing. Our target is an answer in under one second (a target we set, not a requirement of the
  standard). A rules lookup can meet it; a two-minute LLM check cannot. We design for the order to go
  ahead with no card when the service is slow or down; how long an EHR waits and what it shows on a
  failure is the EHR's behaviour, not fixed by CDS Hooks (**to verify** with the target EHR; in this
  project, the simulator).
- **Alternatives:** run the full documentation check inside the hook (far too slow); an earlier
  ordering hook such as `order-select` (not needed: the lookup should use the final order).
- **Checks:** response-time test; behaviour test with the service stopped (no card, no error to the
  clinician).

### D2.2 The documentation check runs in the background when the order is saved *(open, decision 2)*

- **Decision (recommended):** when a signed order is saved, the FHIR server notifies the API through a
  FHIR Subscription (rest-hook), the API creates the case and a job, and the worker runs the check
  (ADR 023). The case app also runs it on demand if no result exists yet.
- **Reason:** the check takes about two minutes per case with the local model; precomputing means the
  specialist opens a finished result instead of waiting.
- **To verify:** HAPI FHIR's R4 rest-hook subscription delivery end to end. **Fallback:** the API polls
  the FHIR server for new signed orders at a fixed interval.
- **Alternatives:** run only when the specialist opens the case (simple, but they wait about two
  minutes every time); create the case from inside the hook (puts work and side effects in the
  time-critical path).
- **Checks:** a new order produces exactly one case; results are ready before the work item appears.

### D2.3 One case per order, so retries never duplicate

- **Decision:** a case is keyed by the order's identifier; a repeated notification, a retry or a
  re-check updates the same case and adds a new version (existing rule: a re-check saves a new
  version and never overwrites a person's edits).
- **Reason:** notifications can arrive more than once; duplicate cases would split the work and the
  audit trail. This is the system's answer to the "idempotent submissions" requirement, since it
  never submits to payers itself.
- **Alternatives:** create a case per notification and merge later (error-prone).
- **Checks:** sending the same notification twice leaves one case.

### D2.4 The case app is launched from the EHR in patient and order context *(open, decision 1)*

- **Decision:** EHR launch per [SMART App Launch v2.2.0](https://hl7.org/fhir/smart-app-launch/app-launch.html):
  the patient comes as the `patient` launch parameter and the order as a reference in `fhirContext`,
  which can carry references to resources other than Patient and Encounter
  ([scopes and launch context](https://hl7.org/fhir/smart-app-launch/scopes-and-launch-context.html)).
  Recommended app form: a server-rendered web app served by the existing Python API (a confidential
  SMART client).
- **Reason (form):** one language and one deployable for a screen that is mostly tables, quotes and
  forms; the SMART tokens stay on the server.
- **To verify:** requesting the order through a `launch/servicerequest` scope is inferred from the
  specification's naming rule, not shown in an example. **Fallback:** the work item carries the order
  reference, and the app reads it after launch.
- **Alternatives:** a JavaScript single-page app with a public SMART client (richer interface, a second
  language and build chain); a standalone app with its own login (the adoption problem step 1 removed).
- **Checks:** launch from a work item opens the right patient and order; the app refuses to open
  without a valid launch.

### D2.5 Results go back to the EHR as a work item plus a summary document

- **Decision:** the worker writes a FHIR [Task](https://hl7.org/fhir/R4/task.html) for the order
  (status, owner, the order as its focus, the readiness result as business status) and a
  DocumentReference with the reviewer summary. The DTR QuestionnaireResponse is added with the FHIR
  layer (Stage B), once the pack has a Questionnaire and the DTR version is decided.
- **Reason:** in FHIR, Task is the resource for a work item, and the document keeps the cited evidence
  attached to the chart. Whether a real EHR shows a FHIR Task in its own work queues, and whether it
  allows a third-party app to write at all, depends on the vendor and the site, and many restrict writes
  (**to verify** per EHR). In this project the simulated queue lists Tasks. **Fallback:** if write-back is
  not allowed, the work item lives in the case app and the dashboard, and the EHR keeps only a link.
- **Alternatives:** Task only (the evidence lives only in our app); document only (no queue item).
- **Checks:** written resources validate against FHIR R4; re-checks update the Task rather than adding
  new ones.

### D2.6 Case statuses cover the payer side, with deadlines

- **Decision:** the statuses in `docs/workflow.md` (Checking, Drafted, Needs info, Ready for
  attestation, Attested, Check failed) gain the steps after attestation: Submitted (recorded, sent
  outside the system), Pended by payer, Approved, Denied. Each case shows two clocks: an internal target
  (configurable) and the payer's decision due date. The due date comes from the pack's payer rules with
  their source: for Medicare Advantage, Medicaid and CHIP, CMS-0057-F's 72 hours for expedited and 7
  calendar days for standard requests
  ([CMS FAQ](https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/improving-prior-authorization-processes));
  these timeframes do not apply to exchange (QHP) plans, and the rule allows extensions in some
  circumstances (exact conditions **to confirm** in the regulation text before building). Original
  Medicare's hospital outpatient prior authorization (the facet joint pack) has its own timeframes,
  stated on the [CMS OPD page](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services)
  (7 calendar days standard for requests from 2025-01-01, 2 business days expedited). No due date for
  documentation-only cases.
- **Reason:** tracking is the step where requests are lost; a due date shows the team which payer
  responses are late and what to chase.
- **Alternatives:** leave tracking entirely to the EHR (no link between the evidence and the
  outcome).
- **Checks:** status-transition tests; due-date calculation tests per payer rule.

### D2.7 A payer's request for more information re-runs the gap check

- **Decision:** the specialist records the payer's request and marks which criteria it concerns (the
  system suggests matches by criterion name; the person confirms). When new documents for the patient
  arrive, the check re-runs and the gap list shows what the payer's request still lacks.
- **Reason:** "pended for more information" is a common source of delay, and the gap check already
  does the work; a person confirms the mapping because payer letters vary and a wrong match would hide
  a gap.
- **Alternatives:** have the LLM map the payer letter to criteria automatically (more error-prone; can
  be measured and added later).
- **Checks:** a recorded request plus a new document updates the gap list for that request.

### D2.8 The case store is the single record; Power Apps shows it *(open, decision 3)*

- **Decision (recommended):** the authorization number, approved units, validity dates and payer
  reference are recorded in the case (PostgreSQL, through the API), with the audit log; Power Apps reads
  them through the API (ADR 015) and does not keep its own copy.
- **Reason:** one record means one audit trail and no drift between two copies. This refines step 1,
  which said the Power Apps record could hold them.
- **Alternatives:** keep these values in Power Apps / Dataverse (a second record for the same case;
  ADR 025 already rejected Dataverse as the system of record for cases).
- **Checks:** a value entered in the case app appears on the dashboard; the dashboard cannot edit it.

### D2.9 Downtime falls back to today's process

- **Decision:** if the AI layer is unavailable, orders still reach the EHR's work queue and staff work
  them manually as they do today; queued jobs resume from the job table when it returns (ADR 023). The
  order-entry check failing shows no card (D2.1).
- **Reason:** a hospital cannot let authorization stop because a support tool is down; the tool only
  adds information to an existing process.
- **Checks:** with the worker stopped, orders and the EHR queue are unaffected; jobs complete after
  restart.

### D2.10 The local stack simulates the EHR

- **Decision:** HAPI FHIR server as the EHR's FHIR store (ADR 021), the open-source SMART Launcher as
  the EHR launch simulator ([smart-launcher-v2](https://github.com/smart-on-fhir/smart-launcher-v2),
  Apache-2.0, available as a Docker image), and the existing API, worker, PostgreSQL, Ollama and
  Phoenix. Synthetic patients, coverage, orders and documents are loaded into HAPI (data contracts:
  step 3).
- **To verify:** whether the official launcher passes `fhirContext`; a fork adds it
  ([aehrc/smart-launcher-v2](https://github.com/aehrc/smart-launcher-v2)). **Fallback:** D2.4's
  fallback (order reference read from the work item).
- **Alternatives:** an EHR vendor sandbox (needs registration and vendor terms; not needed to show the
  pattern).

## 4. Built versus new

| Part | State |
|---|---|
| Ingestion, extraction, grounding, merge, validations | Built (Stage A, phases 1–3) |
| Rule checks, gap list, reviewer summary | Stage A, steps 6–7 |
| Pack lookup with the "auth required" answer | New (Stage B, first) |
| CDS Hooks service, subscription or polling handler, case API, job table, worker | New |
| Case app (SMART launch), FHIR write-back | New |
| Statuses after attestation, deadlines, request-for-information loop | New |
| Power Apps dashboard over the API | New (narrowed from spec phase 5) |

## 5. Left for later steps

- **Identity (step 5):** the case app authenticates through the EHR launch, while Power Apps uses Entra
  ID (ADR 024). How the two map to one set of users and roles is settled in step 5, before either is
  built.
- **Data contracts (step 3):** exact FHIR resources and fields read and written, payer and service
  codes and their sources (the CPAP code E0601 still needs a primary source), and how the synthetic data
  is loaded into HAPI.

## 6. Owner decisions for this step

| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | Case app form | Server-rendered web app in the Python API | One language and deployable; tokens stay on the server; the screen is mostly tables and forms |
| 2 | When the check runs | In the background when the order is saved (subscription, polling as fallback), plus on demand | Results ready before the specialist opens the case |
| 3 | Where authorization number and dates live | In the case store, shown read-only in Power Apps | One record, one audit trail |

## 7. What changes if this is approved

- `docs/architecture.md` and the README diagrams are redrawn from section 2; `docs/workflow.md` gains
  the new statuses and deadlines.
- A new ADR records D2.1 to D2.10.
- Stage B of the plan is rebuilt in this order: pack lookup with the auth answer, FHIR data loading,
  case API and worker, write-back, case app, order-entry check, statuses and deadlines, dashboard.
