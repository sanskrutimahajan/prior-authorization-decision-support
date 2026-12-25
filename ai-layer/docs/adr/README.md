# Architecture Decision Records

| ADR | Decision | Status |
|---|---|---|
| [001](001-local-llm.md) | Local LLM inference only (Qwen 2.5 7B on Ollama); no third-party LLM provider receives patient data; cases stay in the local database, Power Apps traffic passes through Microsoft's cloud | Accepted, amended 2026-11-19 and 2026-12-20 |
| [002](002-medicare-policy-source.md) | Criteria come only from Medicare NCD/LCD text, cited by section | Accepted |
| [003](003-synthetic-data.md) | Synthetic patients (Synthea) and notes with planted evidence as the answer key | Accepted |
| [004](004-llm-extracts-python-decides.md) | The LLM extracts evidence; Python applies thresholds, dates and AND/OR logic | Accepted |
| [005](005-abstain-over-guess.md) | Abstain ("unclear") rather than guess | Accepted |
| [006](006-phoenix-tracing.md) | Arize Phoenix for tracing (OpenTelemetry) | Accepted |
| [007](007-cpap-first.md) | CPAP as the first service | Accepted, amended 2026-12-20 |
| [008](008-fixed-split.md) | Dev/test split fixed before any building | Accepted, amended 2026-12-20 |
| [009](009-provider-side-dtr-role.md) | Provider-side documentation-readiness tool in the DTR role; no coverage determinations | Accepted, amended 2026-12-20 |
| [010](010-fhir-r4-data-model.md) | FHIR R4 / US Core data model | Accepted |
| [011](011-structured-first.md) | Structured data first (deterministic FHIR queries), LLM only for narrative text | Accepted |
| [012](012-questionnaire-response-and-attestation.md) | Draft QuestionnaireResponse with answer origin; clinician attestation before final | Accepted |
| [013](013-hipaa-technical-safeguards.md) | HIPAA technical safeguards built into the API | Accepted, amended 2026-12-20 |
| [014](014-governance-artifacts.md) | Governance artifacts: model card, validation report, monitoring plan | Accepted, amended 2026-12-20 |
| [015](015-on-premises-data-gateway.md) | Power Apps reaches the local API through the on-premises data gateway | Accepted (to verify), amended 2026-12-20 |
| [016](016-agent-optional.md) | LangGraph agent optional; kept only if an ablation justifies it | Accepted |
| [017](017-policy-packs.md) | Policy packs; the engine has no service-specific code | Accepted |
| [018](018-pack-selection.md) | Pack selection by payer + jurisdiction or plan + service code + date of service | Accepted |
| [019](019-check-types.md) | Rules expressed as reusable check types | Accepted |
| [020](020-facet-joint-second-pack.md) | Facet joint interventions as the second pack, replacing home oxygen | Accepted |
| [021](021-components.md) | Components: FastAPI, worker, HAPI FHIR, PostgreSQL + pgvector, Ollama, Phoenix | Accepted, amended 2026-12-20 |
| [022](022-no-runtime-policy-retrieval.md) | No runtime policy retrieval; checklist selected by lookup | Accepted |
| [023](023-postgres-job-table.md) | Background jobs via a PostgreSQL job table | Accepted |
| [024](024-entra-identity.md) | Identity via Microsoft Entra ID tokens and app roles | Accepted (gateway token pass-through unverified), amended 2026-12-20 |
| [025](025-dataverse-system-of-record-rejected.md) | Dataverse as the system of record for cases | Rejected |
| [026](026-worker-polls-dataverse-rejected.md) | Worker polls Dataverse instead of a gateway | Rejected |
| [027](027-unusable-mention-status.md) | A field status for "mentioned without a usable value" | Accepted |
| [028](028-check-declarations-and-verdict-inputs.md) | Check declarations in the pack; how field status becomes a verdict | Accepted |
| [029](029-ehr-launched-app-and-order-entry-check.md) | Cases worked in an EHR-launched app; requirement check at order entry; Power Apps as dashboard | Accepted |
| [030](030-workflow-and-integration.md) | Workflow and integration with the EHR (order-entry lookup, background check, one case per order, write-back, statuses and deadlines) | Accepted |
| [031](031-data-contracts.md) | Data contracts with the EHR (US Core 6.1.0), code sources, pack lookup metadata, synthetic data loading | Accepted |
| [032](032-safety-controls-and-change-control.md) | Safety controls, change control, shadow then assisted mode, error reporting | Accepted |
| [033](033-security-identity-and-data-protection.md) | Security: one identity across entry paths, scoped access, audit scope, data protection | Accepted |
| [034](034-pilot-and-rollout.md) | Pilot and rollout plan; this project delivers an end-to-end demo and a playbook | Accepted |
| [035](035-model-independent-provider-layer.md) | Model-independent provider layer (factory, Ollama and OpenAI-style adapters), local servers only | Accepted |
| [036](036-approximate-quote-grounding-on-ocr-pages.md) | Approximate quote grounding on OCR-read pages only (10% edits, unique match, page text stored, flagged) | Accepted |

001–008 decided 2026-11-19; 009–016 and the 001 amendment after the real-world review; 017–024 for
architecture and generality (spec); 025–026 are rejected alternatives, kept for the record; 027–028 and the 008 amendment come from the
extraction-stage plan (`docs/plan-extraction-stage.md`), approved 2026-12-20; 029 and the 2026-12-20
amendments to 007, 009, 015 and 021 come from deployment design step 1, 030 from step 2 and 031 from step 3, 032 and the 014 amendment from step 4, and 033
and the 013 and 024 amendments from step 5, and 034
from step 6 (`docs/deployment/`); 035 (model independence) and 036 (OCR quote grounding) are owner
decisions of 2026-12-20.
Format: context, options considered, decision, consequences. External facts link to primary sources.
