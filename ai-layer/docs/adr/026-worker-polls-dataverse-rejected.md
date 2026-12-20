# ADR 026: The local worker polls Dataverse for checks (rejected)

**Status: Rejected (2026-11-19).** The owner chose the spec's architecture: PostgreSQL behind the FastAPI
API is the system of record, and Power Apps reaches the API through the custom connector and the
on-premises data gateway (ADRs 015, 021, 023, 024). Originally numbered 018; renumbered to free that
number for the spec's ADR 018. Kept for the record of options considered.


**Context.** Cases live in Dataverse (ADR 025). The readiness check runs on a machine inside the
(simulated) provider network, next to the local LLM (ADR 001) and the FHIR server. Something has to start
a check when a specialist creates a case or asks for a re-check, and the results have to reach Dataverse.
ADR 015 assumed Power Apps would call a local API through a custom connector and the on-premises data
gateway; that path was never confirmed to carry the users' Entra ID tokens.

**Options considered.** (a) Power Apps calls a local API through a custom connector and the gateway
(ADR 015). (b) The local worker polls Dataverse for cases waiting to be checked and writes results back.

**Decision.** (b), decided by the owner 2026-11-19.
- Power Apps sets a case's status to "Checking" (new case or re-check). It does not call our code.
- The worker polls Dataverse through the
  [Dataverse Web API (OData v4)](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/webapi/overview)
  for cases in "Checking", at an interval set in config.
- The worker signs in as an unlicensed
  [application user with server-to-server authentication](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/use-single-tenant-server-server-authentication),
  with a custom security role limited to the tables it needs. The credential (preferably a certificate)
  stays on the machine and is never committed.
- To avoid two workers or a user and the worker writing over each other, updates use
  [conditional operations with If-Match](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/webapi/perform-conditional-operations-using-web-api).
- The worker writes the draft answers, evidence, extraction path, versions and hashes, then sets the
  status to "Drafted" or "Check failed". It never overwrites an answer a person edited or entered;
  it stores its new suggestion next to it.

**Consequences.**
- No inbound connection to the local machine; only outbound HTTPS to Dataverse. No custom connector or
  on-premises data gateway is needed for the core workflow, so ADR 015 would have been superseded, and the question
  of passing Entra tokens through the gateway goes away.
- A check starts up to one poll interval after it is requested.
- Users never call our code, so the users' identity, roles and access audit are Dataverse's job
  (ADR 025 open question 2); the worker's own writes are attributed to its application user.
- PostgreSQL no longer needs a job table; it keeps the LLM cache, chunk embeddings and run metadata.
- Phase 5 of the spec changes from "custom connector through the gateway" to Dataverse tables, the
  application user and Power Apps screens.
