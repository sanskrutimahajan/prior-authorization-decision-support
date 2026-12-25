# Architecture

Status: agreed design, updated 2026-12-20 for hospital deployment (ADRs 029, 030; design steps 1 and 2
in [docs/deployment/](deployment/)). Nothing below is built yet except the pieces marked **built**.
Decisions are in [docs/adr/](adr/README.md); the case workflow is in [workflow.md](workflow.md).

Every component had to pass one test: *what breaks or becomes unrealistic without it?* Four proposals
failed it and were removed: runtime policy retrieval (ADR 022), re-checking only the affected criteria, a
separate vector database, and a separate job-queue system (ADR 023). Two Dataverse-based alternatives were
considered and rejected (ADRs 025, 026).

## Components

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
    PG[("PostgreSQL + pgvector<br/>cases · verdicts · evidence · versions<br/>audit log · job table · LLM cache")]
    OL["Local LLM server<br/>default: Ollama + Qwen 2.5 7B"]
    PX["Phoenix<br/>traces"]
    PK["Versioned repo files<br/>policy packs · prompts · config"]
  end
  subgraph cloud["Microsoft cloud"]
    PA["Power Apps<br/>queue + KPI dashboard"]
  end
  ORD -- "order-sign" --> CDS
  CDS --> PK
  FS -- "new order" --> API
  WQ -- "launch" --> APP --> API
  API --> PG
  W -- "claim jobs, save results" --> PG
  W -- "FHIR reads + write-back" --> FS
  W --> OL
  W -- "OpenTelemetry spans" --> PX
  PK --> W
  PA -- "connector + gateway (read-only)" --> API
```

| Component | Purpose | Why it's needed | Decision |
|---|---|---|---|
| Order-entry check (CDS Hooks service) | Answers "prior authorization / documentation only / not required" when an order is signed | It is the first decision authorization staff make; a rules lookup is fast enough for the signing moment | ADR 029, 030 |
| Case app (SMART EHR launch) | Where specialists, UR nurses and clinicians work a case, in the patient's and order's context | Staff work in the EHR; a separate login is the usual adoption failure | ADR 029, 030 |
| API service (FastAPI) | Cases, actions, authorization, audit writes; serves the case app; receives new-order notifications | One entry point, so every access (including views) is authorized and logged | ADR 021, 013, 030 |
| Worker | Runs readiness checks in the background; writes results back to the EHR | Local LLM extraction takes about two minutes per case; users must not wait | ADR 021, 030 |
| [HAPI FHIR](https://hapifhir.io/) server + SMART launcher | Stand in for the hospital EHR's FHIR API and app launch | So the read, write-back and launch code carries over. Fallback if memory is tight: FHIR files behind the same interface | ADR 021, 030 |
| PostgreSQL + [pgvector](https://github.com/pgvector/pgvector) | Cases, verdicts, evidence, versions, audit log, job table, LLM cache; the single record of each case | One durable store; audit and versioning need transactions | ADR 021, 023, 030 |
| Local LLM server (default Ollama with Qwen 2.5 7B; any local server through an adapter) | Extraction model | Inference stays local; the model is swappable by configuration, and non-local servers are refused | ADR 001, 035 |
| Phoenix | Traces for every check | Traceability requirement | ADR 006 |
| Power Apps (existing app) + connector + on-premises gateway | The authorization team's queue and KPI dashboard, read-only over the API | Team leads need queue and turnaround views; the app exists | ADR 015, 029 |
| Versioned repo files | Policy packs, prompts, config | Reproducibility; every run records the versions used | ADR 017, 008 |

Offline tools, not part of the running system: the case generator (`priorauth_datagen`) and the eval
harness (`priorauth_evals`). The eval harness calls the readiness pipeline directly with a pack and FHIR
data; no API, database or Power Apps is involved.

**Identity.** Two entry paths reach the API: the case app through the EHR launch (SMART; the user is the
`fhirUser` in the ID token), and the Power Apps dashboard with a Microsoft Entra ID token through the
custom connector (ADR 024). An internal user directory links both identities to one user and one role;
the API authorizes and audits by that user (ADR 033). The worker reaches the EHR through SMART Backend
Services with narrowly limited system scopes. Local development uses test tokens. Whether a gateway connection carries
the user's token to the API is unverified (ADR 015, 024).

**Background jobs.** The API inserts a job row when a case is created or a re-check is requested; the
worker claims it from the PostgreSQL job table, so two workers never take the same job, and records
success, failure or timeout. Job rows carry IDs only, never patient text (ADR 023).

## Policy packs

All service- and payer-specific content lives in versioned folders,
`packs/<payer>/<jurisdiction>/<service>/<version>/`; the engine (`src/priorauth/`) has none (ADR 017).
A CI check fails if service-specific terms appear in engine code
([test_service_terms.py](../tests/unit/test_service_terms.py), terms in
[service-terms.txt](../config/service-terms.txt)) (**built**).

| Pack content | Status in `packs/medicare/dme-mac/cpap/v1.1/` |
|---|---|
| Criteria with check parameters, policy reference and exact source sentence; case AND/OR logic | `checklist.json` (**built**; check types, extraction path, resource types and look-back windows not added yet) |
| Hashed policy snapshots | `policies/` (**built**: NCD 240.4; LCD L33718 snapshot pending) |
| Test cases, answer key, frozen split, roster | `dataset/` (**built**) |
| FHIR Questionnaire | not yet |
| Fact-extraction JSON schemas and prompts | not yet |
| Effective dates and service codes (pack-selection metadata) | not yet; the service code needs a primary source |
| Case-generator configuration | not yet (the CPAP generator is still code in `priorauth_datagen`) |

**Pack selection** (ADR 018). Key: payer + jurisdiction or plan + service code + date of service. In
Medicare fee-for-service, an LCD is made by a Medicare Administrative Contractor and covers that
contractor's jurisdiction
([CMS: LCD process](https://www.cms.gov/cms-guide-medical-technology-companies-and-other-interested-parties/coverage/local-coverage-determination-process-and-timeline)),
so jurisdiction is part of the key. Exactly one pack may match; zero or several matches fail loudly.
Not built yet: the offline harness reads `packs.default` from `config/settings.yaml` meanwhile.

**Check types** (ADR 019). Rules are reusable check types (number vs threshold, date order or window,
condition documented, category match, who performed or ordered, AND/OR combination), not per-criterion
code. The final set is confirmed after the facet joint criteria are traced. The AND/OR combination is
**built** (`rules/case_logic.py`).

**Packs:** Medicare CPAP for obstructive sleep apnea, initial coverage (first, ADR 007); Medicare facet joint
interventions (second, ADR 020). The facet joint pack waits until its LCD text is traced.

## Readiness check (what the worker does)

The pipeline is a plain function: pack + FHIR data in, results out. Database reads and writes sit outside
it, so tests and evals run offline.

| Step | What happens | Why it's needed | Code |
|---|---|---|---|
| 1. Select pack | Look up the pack by payer, jurisdiction or plan, service code and date of service | Fixes which criteria apply; records the pack version | `policy/` (checklist loading **built**) |
| 2. Fetch data | FHIR queries limited to each criterion's declared resource types and look-back window; PDF documents become page text (text layer, else local Tesseract OCR), keeping page numbers (`ingest/`, **built**) | Minimum necessary ([DTR](https://hl7.org/fhir/us/davinci-dtr/en/security.html)); less noise for the model | `patients/` (planned) |
| 3. Structured path (A) | Deterministic answers from coded data | Exact where data is coded; no LLM (ADR 011) | `patients/` (planned), `rules/` |
| 4. Retrieve | Hybrid search (embeddings plus full-text) over narrative documents, for remaining criteria only | Real charts are too long to send whole | `retrieval/` (planned) |
| 5. Extract (B) | LLM returns facts as JSON per criterion, with chunk ID and quote | The only step that needs language understanding (ADR 004) | `extraction/`, `llm/` (interface + cache key **built**) |
| 6. Ground | Find each quote in its chunk and compute offsets; not found → "unclear" | Catches made-up evidence (ADR 005) | `grounding/` (**built**) |
| 7. Decide | Python check types turn facts into verdicts and the case result | Testable logic (ADR 004, 019) | `rules/` (case logic **built**) |
| 8. Save | Draft QuestionnaireResponse, gap list, path per answer, versions, hashes | The output users act on, auditable later | worker → PostgreSQL |

Every step is a Phoenix span tagged with run metadata.

**No runtime policy retrieval** (ADR 022). In DTR the payer supplies the Questionnaire for a service
through the [`$questionnaire-package` operation](https://hl7.org/fhir/us/davinci-dtr/en/specification.html#retrieving-questionnaire-packages);
nobody searches policy text per request. Here the pack is selected by lookup. Policy text stays attached to
each criterion as its citation (ADR 002). Retrieval is used only for narrative patient documents.

```mermaid
sequenceDiagram
  participant PA as Power Apps
  participant API as API (FastAPI)
  participant DB as PostgreSQL
  participant W as Worker
  participant F as HAPI FHIR
  participant O as Local LLM
  PA->>API: POST /cases (via connector + gateway, Entra token)
  API->>API: validate token, check role
  API->>DB: insert case (status Checking) + job row + audit entry
  W->>DB: claim job
  W->>W: select pack
  W->>F: minimum-necessary FHIR queries
  W->>W: Path A on coded data
  W->>O: Path B: extract facts (remaining criteria, retrieved chunks)
  W->>W: ground quotes, apply check types
  W->>DB: draft answers, evidence, gap list, new version, status Drafted (or Check failed)
  PA->>API: GET /cases/{id}
  API->>DB: read case + audit entry (view)
```

## API

Each endpoint maps to a user action (spec). Every call is authorized by role and written to the audit log.

| Endpoint | Action |
|---|---|
| `POST /cases` | Create a case for a patient and order; queue a check |
| `GET /cases?status=` | The work queue |
| `GET /cases/{id}` | Draft, verdicts, evidence, gaps, version history |
| `PATCH /cases/{id}/answers/{criterion}` | Edit an answer, with a required reason |
| `POST /cases/{id}/request-info`, `/recheck`, `/submit-for-attestation`, `/attest` | Status transitions |
| `GET /cases/{id}/questionnaire-response` | Export the attested result |
| `GET /cases/{id}/audit` | Access history, restricted by role |
| `POST /cases/{id}/submission` | Record that the package was sent outside the system (date, channel, payer reference) |
| `POST /cases/{id}/payer-response` | Record approved (authorization number, units, validity dates), pended (with the payer's request) or denied |
| New-order notification endpoint | Receives the FHIR Subscription notification (or the polling result) and creates or updates the case for the order |
| CDS Hooks discovery and service endpoints | The order-entry check ([CDS Hooks specification](https://cds-hooks.org/specification/current/)) |

Endpoint names for the new rows are placeholders until the case API is built (Stage B); the actions are
fixed by ADR 030.

## Open items

- ~~Service code for CPAP~~ Settled 2026-12-20 (ADR 031): HCPCS E0601, sourced from the CMS Master List
  and the coding table of LCD L33718.
- Items to verify before their part is built (ADR 030): order context through SMART `fhirContext`, HAPI
  FHIR subscription delivery, launcher support for `fhirContext`, EHR behaviour when the order-entry check
  fails, EHR write-back permissions, CMS-0057-F extension conditions; and (ADR 031) the value set
  Coverage.type binds to, the LOINC codes for a home sleep apnea test report and the other document
  types, the ICD-10-CM source citation, the FHIR Validator's download, licence and run time.
- Database table design (cases, answers, evidence, origin, hashes, versions, audit, jobs) is not specified yet.
- Gateway token pass-through, the Power Apps plan (custom connectors and gateway) and the Entra tenant are
  unverified (ADR 015, 024).
- Which DTR version to target (US Core settled: 6.1.0, ADR 031).
- The MAC covering Massachusetts and its facet joint LCD (ADR 020).
