# ADR 024: Identity via Microsoft Entra ID tokens and app roles

**Context.** The API must know who each user is and whether they are a prior-auth specialist or a
clinician (ADR 013). Power Apps users already sign in with Microsoft Entra ID. Entra lets an application
define app roles that are assigned to users; when an app calls an API, the
[roles claim is included in the access token](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps).

**Options considered.** (a) A custom login and user table in the API. (b) Entra ID tokens validated by the
API, with roles from Entra app roles.

**Decision.** (b). The API's app registration defines two app roles (specialist, clinician). The custom
connector (ADR 015) sends the user's token; the API validates it and reads the user's unique ID and role.
Local development uses test tokens.

**Consequences.**
- No login system to build; unique user IDs come from Entra.
- Needs an Entra tenant where app registrations and app roles can be created. Open: which tenant hosts the
  owner's Power Apps environment; if app roles can't be created there, use a free Azure account's tenant.
- **Unverified risk:** the connector reaches the API through the on-premises data gateway. Microsoft's
  [custom connector FAQ](https://learn.microsoft.com/en-us/connectors/custom-connectors/faq) lists OAuth 2.0
  (including Microsoft Entra ID) among supported authentication types and excludes only API key for the
  gateway, but no Microsoft page found states that the signed-in user's Entra token is passed through a
  gateway connection. This must be tested early in Phase 5 preparation; if it fails, ADRs 015 and 024 are
  revisited.

## Amendment (2026-12-20, deployment design step 5; see ADR 033)

Entra ID is now one of two entry paths. Staff working cases arrive through the EHR launch (SMART, user
identified by the `fhirUser` claim); the Power Apps dashboard uses Entra ID as decided above. An internal
user directory links both identities to one user and one role, and the API authorizes and audits by that
user. Roles still come from the hospital's identity provider (for example Entra app roles), synchronised
into the directory.
