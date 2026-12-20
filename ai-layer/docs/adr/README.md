# Architecture Decision Records

| ADR | Decision | Status |
|---|---|---|
| [001](001-local-llm.md) | Local LLM inference only (Qwen 2.5 7B on Ollama); no third-party LLM provider receives patient data; cases stay in the local database, Power Apps traffic passes through Microsoft's cloud | Accepted, amended 2026-11-19 |
| [002](002-medicare-policy-source.md) | Criteria come only from Medicare NCD/LCD text, cited by section | Accepted |
| [003](003-synthetic-data.md) | Synthetic patients (Synthea) and notes with planted evidence as the answer key | Accepted |
| [004](004-llm-extracts-python-decides.md) | The LLM extracts evidence; Python applies thresholds, dates and AND/OR logic | Accepted |
| [005](005-abstain-over-guess.md) | Abstain ("unclear") rather than guess | Accepted |
| [006](006-phoenix-tracing.md) | Arize Phoenix for tracing (OpenTelemetry) | Accepted |
| [007](007-cpap-first.md) | CPAP as the first service | Accepted |
| [008](008-fixed-split.md) | Dev/test split fixed before any building | Accepted |
| [009](009-provider-side-dtr-role.md) | Provider-side documentation-readiness tool in the DTR role; no coverage determinations | Accepted |
| [010](010-fhir-r4-data-model.md) | FHIR R4 / US Core data model | Accepted |
| [011](011-structured-first.md) | Structured data first (deterministic FHIR queries), LLM only for narrative text | Accepted |
| [012](012-questionnaire-response-and-attestation.md) | Draft QuestionnaireResponse with answer origin; clinician attestation before final | Accepted |
| [013](013-hipaa-technical-safeguards.md) | HIPAA technical safeguards built into the API | Accepted |
| [014](014-governance-artifacts.md) | Governance artifacts: model card, validation report, monitoring plan | Accepted |
| [015](015-on-premises-data-gateway.md) | Power Apps reaches the local API through the on-premises data gateway | Accepted (to verify) |
| [016](016-agent-optional.md) | LangGraph agent optional; kept only if an ablation justifies it | Accepted |
| [017](017-policy-packs.md) | Policy packs; the engine has no service-specific code | Accepted |
| [018](018-pack-selection.md) | Pack selection by payer + jurisdiction or plan + service code + date of service | Accepted |
| [019](019-check-types.md) | Rules expressed as reusable check types | Accepted |
| [020](020-facet-joint-second-pack.md) | Facet joint interventions as the second pack, replacing home oxygen | Accepted |
| [021](021-components.md) | Components: FastAPI, worker, HAPI FHIR, PostgreSQL + pgvector, Ollama, Phoenix | Accepted |
| [022](022-no-runtime-policy-retrieval.md) | No runtime policy retrieval; checklist selected by lookup | Accepted |
| [023](023-postgres-job-table.md) | Background jobs via a PostgreSQL job table | Accepted |
| [024](024-entra-identity.md) | Identity via Microsoft Entra ID tokens and app roles | Accepted (gateway token pass-through unverified) |
| [025](025-dataverse-system-of-record-rejected.md) | Dataverse as the system of record for cases | Rejected |
| [026](026-worker-polls-dataverse-rejected.md) | Worker polls Dataverse instead of a gateway | Rejected |

001–008 decided 2026-11-19; 009–016 and the 001 amendment after the real-world review; 017–024 for
architecture and generality (spec); 025–026 are rejected alternatives, kept for the record.
Format: context, options considered, decision, consequences. External facts link to primary sources.
