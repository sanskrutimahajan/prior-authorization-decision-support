# ADR 021: Components

**Context.** Each component must earn its place: if nothing breaks or becomes unrealistic without it, it
is out. That test removed runtime policy retrieval (ADR 022), partial re-checks, a separate vector
database and a separate job-queue system (ADR 023).

**Decision.** Six running components plus versioned files:

| Component | Purpose | Why it is needed |
|---|---|---|
| API service (FastAPI) | Cases, actions, authorization, audit writes | One entry point, so every access is authorized and logged |
| Worker | Runs readiness checks in the background | Local LLM extraction is slow; users must not wait on a blocking request |
| HAPI FHIR server | Holds synthetic patient data, served over the FHIR API | Stands in for the hospital EHR's FHIR API, so the read code carries over |
| PostgreSQL + pgvector | Cases, verdicts, evidence, versions, audit log, job table, LLM cache, chunk embeddings, full-text index | One durable store; audit and versioning need transactions |
| Ollama | Local LLM and local embedding model | Inference stays local (ADR 001) |
| Phoenix | Traces for every check | Traceability requirement (ADR 006) |
| Versioned repo files | Policy packs, prompts, config | Reproducibility; every run records the versions used |

The existing Power Apps work-queue app is the UI and reaches the API through the on-premises data gateway
(ADR 015). The case generator and eval harness are offline tools, not part of the running system.

**Consequences.** HAPI FHIR adds memory load beside a local 7B model; the fallback if memory is tight is
FHIR files behind the same interface. Compared with ADR 006, which rejected Langfuse partly for its extra
services, these components each pass the test above; Langfuse's extra services did not.

## Amendment (2026-12-20; see ADR 029)

Two components are added: an EHR-launched app for working cases (SMART App Launch) and a CDS Hooks
endpoint for the requirement check at order entry. Power Apps becomes the queue and KPI dashboard. In
this project the EHR is the HAPI FHIR server with a SMART launch simulator. Details are decided in
deployment design step 2.
