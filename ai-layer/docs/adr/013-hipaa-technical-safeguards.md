# ADR 013: HIPAA technical safeguards built in

*History: a Dataverse-based revision of this ADR was written on 2026-11-19 and reverted the same day,
when the owner chose the spec's architecture (the API is the single entry point; see ADRs 021, 024 and the
rejected ADRs 025, 026).*

**Context.** A system holding ePHI must meet the technical safeguards in
[45 CFR 164.312](https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-C/section-164.312):
access control, audit controls, integrity, person or entity authentication, and transmission security.
This project uses synthetic data only, but it is built to be deployable inside a provider organization.
All user access goes through the FastAPI service (ADR 021).

**Options considered.** (a) Skip safeguards because the data is synthetic. (b) Build them in now, in the
API that every request passes through.

**Decision.** (b), mapped to the five standards:
- **Access control:** role-based access with at least two roles, read from the user's Entra ID app roles
  (ADR 024): prior-auth specialist (view, edit, request information) and clinician (view, edit, attest).
  Only clinicians can attest. Every user has a unique ID.
- **Audit controls:** the API logs every view, edit and attestation of a case (who, which patient, what,
  when) in an append-only access log, separate from application logs. Append-only is enforced in the
  database (the application's role cannot update or delete audit rows), and each entry carries the hash of
  the previous entry so a removed or altered row is detectable.
- **Integrity:** stored outputs carry hashes; an attestation records the hash of exactly what was attested,
  and attested cases cannot be edited (a change needs a new case version).
- **Person or entity authentication:** every API call carries a validated Entra ID token (ADR 024);
  local development uses test tokens.
- **Transmission security:** TLS on every network connection, including through the gateway (ADR 015).

**Consequences.** Extra infrastructure for a synthetic-data project. Implementing these controls does not
make a deployment compliant; a real site would still need its own risk analysis, policies and agreements.
This is design guidance, not legal advice.

## Amendment (2026-12-20, deployment design step 5; see ADR 033)

- **Audit controls** also cover the worker's FHIR reads and writes and every order-entry lookup, logged
  with IDs under a system identity, so every access to patient data is audited.
- **Access control** adds the roles of ADR 033 (UR nurse, team lead, privacy / audit officer, policy
  owner) and patient-scoped or system-scoped FHIR access per component.
- **Integrity and confidentiality of derived data:** caches holding document text and the local traces
  get the same protection as the case store in a deployment.
