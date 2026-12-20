# Deployment design, step 5: security

Status: **approved by the owner, 2026-12-20**, with recommended decisions 1-4 (recorded in ADR 033 and
the 2026-12-20 amendments to ADRs 013 and 024). Builds on steps 1 to 4 (approved; ADRs 029 to 032) and
on ADR 013 (HIPAA technical safeguards built into the API) and ADR 024 (Entra ID). It resolves the
identity question carried from step 2, sets who can do what, how each component authenticates, how
patient data is protected at rest and in transit, and how the threats specific to an LLM reading
outside documents are handled. Implementing these controls does not make a deployment compliant; a
site still needs its own risk analysis, policies and agreements (ADR 013).

## 1. Identity: one user, two ways in *(decision 1)*

- **Problem:** the case app is opened from the EHR (SMART launch), while the Power Apps dashboard signs
  users in with Microsoft Entra ID (ADR 024). Without a link, the same person would have two unrelated
  identities and roles could disagree.
- **Decision (recommended):** one internal user directory in the case store. Each user record holds the
  role and the identities that point to it: the EHR user (the `fhirUser` claim, see below) and the Entra
  object ID. The API authorizes every request by the internal user's role, whichever way the request
  came in, and the audit log records the internal user.
- **Where the case app's identity comes from:** the app requests the `openid` and `fhirUser` scopes; the
  EHR then issues an ID token whose `fhirUser` claim is the URL of the FHIR resource for the user (for
  staff, a Practitioner), and the app validates the token (issuer, keys, signature) as the
  specification describes ([SMART App Launch 2.2.0](https://hl7.org/fhir/smart-app-launch/scopes-and-launch-context.html)).
- **Where roles come from:** at a site, from the hospital's identity provider (Entra app roles or group
  membership, ADR 024), synchronised into the directory; in this project, from a seed file, with test
  identities only.
- **Reason:** one role model and one audit identity per person, whichever screen they use; the EHR
  launch needs no second login.
- **Alternatives:** require an Entra sign-in inside the case app as well (a second login inside the EHR,
  the adoption problem step 1 removed); trust roles from the EHR token (SMART defines who the user is,
  not their role in this system).

## 2. Roles and permissions

| Action | Authorization specialist | UR nurse | Clinician | Team lead | Privacy / audit officer | Policy owner |
|---|---|---|---|---|---|---|
| View a case (logged) | yes | yes | yes (own patients' orders) | summary only | yes (for audit) | no |
| Edit an answer (reason required) | yes | yes | yes | no | no | no |
| Request documents, re-check | yes | yes | no | no | no | no |
| Attest | no | no | **only role** | no | no | no |
| Record submission and payer response | yes | yes | no | no | no | no |
| Report a problem on a finding | yes | yes | yes | yes | no | no |
| View dashboard (queue, deadlines, KPIs) | yes | yes | no | yes | no | no |
| View the audit log | own actions | own actions | own actions | no | **yes** | no |
| Change packs, prompts, models | no | no | no | no | no | through change control only (ADR 032), never at runtime |

Reasons: attestation stays with clinicians (ADR 012); the team lead needs the queue but not the
patient detail (minimum necessary); audit access is separate from case work so that reviewing access
is itself controlled; pack and model changes are releases, not runtime actions.

## 3. How each component authenticates

| Path | Mechanism | Scope of access |
|---|---|---|
| Clinician's EHR → order-entry check | The EHR signs a JWT and sends it as a bearer token on every call; the service verifies it against the EHR's published keys ([CDS Hooks](https://cds-hooks.org/specification/current/)) | The hook request's context and prefetched data only; any FHIR access token the EHR passes is short-lived and used only for that request |
| Staff → case app | SMART EHR launch, confidential client; tokens kept on the server | Patient-scoped, read-only to the resources in step 3 (for example `patient/Patient.r`, `patient/Coverage.r`, `patient/ServiceRequest.r`, `patient/DocumentReference.r`), plus `openid fhirUser` |
| Worker → EHR (no user present) | SMART Backend Services: OAuth 2.0 client credentials with a signed one-time JWT; the server grants only scopes pre-authorized for the client ([Backend Services](https://hl7.org/fhir/smart-app-launch/backend-services.html)) *(decision 2)* | `system/` scopes limited to the step 3 read list and the write-back (Task, DocumentReference); nothing else |
| Team lead → Power Apps → API | Entra ID token through the custom connector and the on-premises gateway (ADRs 015, 024; token pass-through still to verify) | Read-only dashboard endpoints |
| API ↔ PostgreSQL, worker ↔ Ollama | Service credentials from a secret store; Ollama reachable only from the worker (section 5) | Least privilege: the application's database role cannot update or delete audit rows (ADR 013) |

Exact scope names are confirmed against the EHR's (in this project, the simulator's) supported scopes
when Stage B items 3 to 6 are built.

## 4. Audit

- Every view, edit, attestation, submission record, payer response and error report is logged with who
  (internal user and entry path), which patient and order, what, and when, in the append-only,
  hash-chained audit log (ADR 013).
- The worker's FHIR reads and writes are logged with the resource IDs under a system identity, so every
  access to patient data has an audit entry, not only human views.
- Order-entry lookups are logged with patient and order IDs and the answer given.
- Logs carry IDs, not patient text (existing invariant).

## 5. Data protection

| Data | Where | Protection |
|---|---|---|
| Cases, evidence quotes, answers, audit | PostgreSQL | Encrypted storage at a site; access only through the API's database role; retention per the site's policy |
| Document text inside the LLM response cache and the ingestion cache | Today: files under `.cache/` (synthetic data only) | **Decision 3:** in a deployment both caches move into PostgreSQL (ADR 021 already lists the LLM cache there) with the same encryption, access control and retention; the file caches are a development convenience allowed only with synthetic data |
| Prompts and model outputs in traces | Phoenix, local | Traces contain patient text, so Phoenix runs only inside the hospital network, with access limited to the support team and a retention limit (ADR 006: traces stay local) |
| Model inference | Ollama | Binds to 127.0.0.1:11434 by default ([Ollama FAQ](https://docs.ollama.com/faq)). It must never be exposed beyond the worker. **To verify** (third-party reports, not the FAQ): that its API has no built-in login, and that the official Docker image listens on all interfaces. Either way, packaging keeps it on an internal network with no published port |
| Data in transit | All network paths | TLS on every network connection, including through the gateway (ADR 013); loopback-only traffic on one host is the exception |
| Secrets (SMART client keys, Entra app credentials, database passwords) | Secret store / environment | Never in the repository; rotated; the SMART client's private key signs Backend Services JWTs |

**Summary document author** (open from step 3) *(decision 4)*: the reviewer summary written back to the
EHR names a FHIR Device representing this system and its version as author, so machine-generated
content is never mistaken for a person's note.

## 6. Threats specific to this system

| Threat | Control |
|---|---|
| Text inside an outside document tries to instruct the model ("ignore your instructions...") | The model has no tools and cannot act; it can only fill the fixed JSON schema; every value must be a quote found on the page and must state the value; Python check types decide; a person attests. An injected instruction can at worst produce a rejected or "unclear" field |
| A forged or replayed launch opens a case | SMART launch validation (state, issuer, signature); the case app opens only when the launch patient and order match the case (ADR 032) |
| Token theft from the browser | Confidential client: tokens stay on the server; short-lived access tokens |
| A forged order-entry call | The EHR's signed JWT is verified on every call (section 3) |
| Model or dependency tampering | Model pinned by digest (recorded in every run); Python dependencies locked (`uv.lock`); container images pinned by digest at packaging |
| Data leaving the network | Local inference only (ADR 001); no hosted LLM or embedding API; Power Apps traffic covered by the site's agreements with Microsoft, which this project states and does not claim (ADR 001 amendment) |

## 7. Owner decisions for this step

| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | Identity model | One internal user directory linking the EHR user (`fhirUser`) and the Entra user to one role | One role model and one audit identity; no second login in the EHR |
| 2 | Worker access to the EHR | SMART Backend Services with `system/` scopes limited to the step 3 resources | The standard way for a service with no user present; least privilege |
| 3 | Caches containing document text | In a deployment, inside PostgreSQL with encryption, access control and retention; file caches only with synthetic data | The caches hold patient text and need the same protection as the case store |
| 4 | Author of the summary document | A FHIR Device for this system and version | Machine-written content is never mistaken for a person's note |

## 8. What changes if this is approved

- A new ADR records sections 1 to 6; ADR 024 is amended (Entra is one of two entry paths, linked by the
  directory) and ADR 013 is amended (worker access audited; caches and traces covered).
- `docs/architecture.md` replaces the "two entry paths, decided in step 5" note with the decision.
- CLAUDE.md records that the development file caches are for synthetic data only.
- Stage B items 3 to 6 and 10 implement these controls; packaging (item 10) keeps Ollama and Phoenix on
  an internal network.
