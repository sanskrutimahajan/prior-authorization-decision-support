# Architecture

Status: agreed design, 2026-11-19, following the spec ("Build Handoff", generality revision). Nothing below
is built yet except the pieces marked **built**. Decisions are in [docs/adr/](adr/README.md); the case
workflow is in [workflow.md](workflow.md).

Every component had to pass one test: *what breaks or becomes unrealistic without it?* Four proposals
failed it and were removed: runtime policy retrieval (ADR 022), re-checking only the affected criteria, a
separate vector database, and a separate job-queue system (ADR 023). Two Dataverse-based alternatives were
considered and rejected (ADRs 025, 026).

## Components

```mermaid
flowchart LR
  subgraph cloud["Microsoft cloud"]
    PA["Power Apps<br/>work-queue app (existing)"]
    CC["Custom connector"]
    PA --> CC
  end
  subgraph local["Local machine (simulated provider network)"]
    GW["On-premises<br/>data gateway"]
    API["API service (FastAPI)<br/>authorize · audit · cases"]
    W["Worker<br/>readiness check"]
    PG[("PostgreSQL + pgvector<br/>cases · verdicts · evidence · versions<br/>audit log · job table · LLM cache<br/>embeddings · full-text")]
    FHIR[("HAPI FHIR server<br/>synthetic EHR")]
    OL["Ollama<br/>Qwen 2.5 7B + embeddings"]
    PX["Phoenix<br/>traces"]
    PACKS["Versioned repo files<br/>policy packs · prompts · config"]
  end
  CC -- "HTTPS + user's Entra token" --> GW --> API
  API --> PG
  W -- "claim jobs, save results" --> PG
  W -- "FHIR reads" --> FHIR
  W --> OL
  W -- "OpenTelemetry spans" --> PX
  PACKS --> W
```

| Component | Purpose | Why it's needed | Decision |
|---|---|---|---|
| Power Apps work-queue app (existing) | Where specialists and clinicians work cases | Users need a UI; it already exists | ADR 015 |
| Custom connector + on-premises data gateway | Lets the cloud app reach the local API | A cloud app cannot otherwise reach a machine inside the network | ADR 015 |
| API service (FastAPI) | Cases, actions, authorization, audit writes | One entry point, so every access (including views) is authorized and logged | ADR 021, 013 |
| Worker | Runs readiness checks in the background | Local LLM extraction is slow; users must not wait on a blocking request | ADR 021 |
| [HAPI FHIR](https://hapifhir.io/) server | Holds synthetic patient data, served over the FHIR API | Stands in for the hospital EHR's FHIR API, so the read code carries over. Fallback if memory is tight: FHIR files behind the same interface | ADR 021 |
| PostgreSQL + [pgvector](https://github.com/pgvector/pgvector) | Cases, verdicts, evidence, versions, audit log, job table, LLM cache, chunk embeddings, full-text index | One durable store; audit and versioning need transactions | ADR 021, 023 |
| Ollama | Local LLM and local embedding model | Inference stays local | ADR 001 |
| Phoenix | Traces for every check | Traceability requirement | ADR 006 |
| Versioned repo files | Policy packs, prompts, config | Reproducibility; every run records the versions used | ADR 017, 008 |

Offline tools, not part of the running system: the case generator (`priorauth_datagen`) and the eval
harness (`priorauth_evals`). The eval harness calls the readiness pipeline directly with a pack and FHIR
data; no API, database or Power Apps is involved.

**Identity.** Users sign in to Power Apps with Microsoft Entra ID. The custom connector passes their token;
the API validates it and reads the user's unique ID and role (prior-auth specialist or clinician) from
Entra app roles (ADR 024). Local development uses test tokens. Whether a gateway connection carries the
user's token to the API is unverified and must be tested before Phase 5 (ADR 015, 024).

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
| 2. Fetch data | FHIR queries limited to each criterion's declared resource types and look-back window; PDF documents become page text (text layer, else local Tesseract OCR), keeping page numbers (`ingest/`, **built**) | Minimum necessary ([DTR](https://hl7.org/fhir/us/davinci-dtr/en/security.html)); less noise for the model | `patients/` |
| 3. Structured path (A) | Deterministic answers from coded data | Exact where data is coded; no LLM (ADR 011) | `patients/`, `rules/` |
| 4. Retrieve | Hybrid search (embeddings plus full-text) over narrative documents, for remaining criteria only | Real charts are too long to send whole | `retrieval/` |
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
  participant O as Ollama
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

## Open items

- Service code for CPAP used in pack selection: needs a primary source (LCD L33718 or its policy article);
  the CMS compliance-tips page does not name one.
- Database table design (cases, answers, evidence, origin, hashes, versions, audit, jobs) is not specified yet.
- Gateway token pass-through, the Power Apps plan (custom connectors and gateway) and the Entra tenant are
  unverified (ADR 015, 024).
- Which DTR and US Core versions to target.
- The MAC covering Massachusetts and its facet joint LCD (ADR 020).
