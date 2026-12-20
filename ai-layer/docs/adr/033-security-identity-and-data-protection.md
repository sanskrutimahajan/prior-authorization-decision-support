# ADR 033: Security: one identity across entry paths, scoped access, data protection

**Status:** Accepted (owner, 2026-12-20; deployment design step 5,
[`docs/deployment/05-security.md`](../deployment/05-security.md), which holds the permission matrix, the
component table and the threat list).

**Context.** With cases worked in an EHR-launched app and a Power Apps dashboard signed in with Entra ID
(ADRs 029, 030), the same person reaches the API two ways. ADR 013 sets the HIPAA technical safeguards
in the API; this ADR fixes identity, permissions, component authentication, audit scope, data protection
and the threats specific to an LLM reading outside documents. Implementing these controls does not make
a deployment compliant; a site needs its own risk analysis, policies and agreements.

**Decision.**
1. **One internal user directory.** Each user has one role and links to their EHR identity (the
   `fhirUser` claim of the ID token issued when the case app requests `openid fhirUser`, validated per
   [SMART App Launch 2.2.0](https://hl7.org/fhir/smart-app-launch/scopes-and-launch-context.html)) and
   their Entra object ID. The API authorizes and audits by the internal user. Roles come from the
   hospital's identity provider at a site (synchronised), from a seed file with test identities here.
2. **Permissions** by role (authorization specialist, UR nurse, clinician, team lead, privacy / audit
   officer, policy owner): only clinicians attest; the team lead sees summaries and the dashboard, not
   patient detail; audit access is a separate role; packs, prompts and models change only through change
   control (ADR 032), never at runtime.
3. **Component authentication:** the EHR's signed JWT on every order-entry call
   ([CDS Hooks](https://cds-hooks.org/specification/current/)); the case app as a confidential SMART
   client with patient-scoped read access and server-side tokens; the worker through
   [SMART Backend Services](https://hl7.org/fhir/smart-app-launch/backend-services.html) with `system/`
   scopes limited to the resources in ADR 031; Power Apps with an Entra token through the gateway,
   read-only.
4. **Audit scope:** besides human views, edits and attestations, the worker's FHIR reads and writes and
   every order-entry lookup are logged with IDs, so every access to patient data has an audit entry.
5. **Data protection:** caches holding document text (LLM responses, ingestion) live in PostgreSQL in a
   deployment, with the case store's encryption, access control and retention; the development file
   caches under `.cache/` are allowed only with synthetic data. Phoenix traces contain patient text and
   stay inside the network with limited access and retention. Ollama is reachable only by the worker
   (default bind 127.0.0.1:11434 per the [Ollama FAQ](https://docs.ollama.com/faq); container packaging
   keeps it on an internal network with no published port). TLS on every network path; secrets never in
   the repository.
6. **Summary author:** the reviewer summary written to the EHR names a FHIR Device representing this
   system and its version.
7. **LLM-specific threats:** text in an outside document cannot make the model act: it has no tools,
   fills a fixed schema, every value must be a grounded quote that states the value, Python decides, and
   a person attests.

**Consequences.**
- To verify (third-party reports): Ollama's API has no built-in login; the official Ollama Docker image
  listens on all interfaces. Packaging controls apply either way.
- Exact scope names are confirmed against the EHR's (the simulator's) supported scopes when Stage B
  items 3 to 6 are built.
- ADRs 013 and 024 are amended accordingly.
