# ADR 025: Dataverse is the system of record for cases (rejected)

**Status: Rejected (2026-11-19).** The owner chose the spec's architecture: PostgreSQL behind the FastAPI
API is the system of record, and Power Apps reaches the API through the custom connector and the
on-premises data gateway (ADRs 015, 021, 023, 024). Originally numbered 017; renumbered to free that
number for the spec's ADR 017. Kept for the record of options considered.


**Context.** The existing Power Apps prior-auth app stores Cases, Requirements and Decisions in Dataverse.
The proposed architecture added a FastAPI service, a background worker, a HAPI FHIR server (stand-in for
the EHR) and PostgreSQL. It had to be decided which store owns the case record: the work-queue status,
answers, edits with reasons, attestation and version history.

**Options considered.** (a) PostgreSQL behind the API owns cases; Dataverse holds nothing for the AI
layer. (b) Dataverse owns cases; the AI layer computes readiness and writes its results there. (c) Both,
kept in sync.

**Decision.** (b), decided by the owner 2026-11-19. Dataverse holds the case record: status, the draft and
final QuestionnaireResponse answers with evidence and origin, edits and their reasons, attestation and
versions. Patient clinical data stays in the FHIR server; Dataverse holds the evidence quotes and answers
derived from it (allowed by the ADR 001 amendment).

**Consequences.**
- The existing app keeps its data model and Power BI reports; no second case store to keep in sync.
- PostgreSQL no longer holds cases, verdicts or the access audit. What it still holds (job state, LLM
  cache, chunk embeddings, run metadata) depends on the open questions below.
- The readiness pipeline must not depend on Dataverse: it takes FHIR data and a Questionnaire and returns
  results, so the eval harness and tests run offline without Dataverse.
- Users read and edit cases in Power Apps directly against Dataverse, not through our API, so our API can
  no longer log every view. Access audit, role enforcement (specialist vs clinician, clinician-only
  attestation) and read-only attested cases must come from Dataverse features or Power Apps logic
  (covered by a Dataverse-based ADR 013 revision, since reverted).

**Open questions (not decided here).**
1. ~~How a check is triggered and how results reach Dataverse.~~ Decided: the local worker polls
   Dataverse (ADR 026, also rejected).
2. ~~Which Dataverse features provide access audit, roles and locking.~~ Was answered by a Dataverse-based ADR 013 revision, since reverted.
3. ~~How the attestation hash is computed and stored.~~ Was: the worker computes it (reverted with ADR 013).
