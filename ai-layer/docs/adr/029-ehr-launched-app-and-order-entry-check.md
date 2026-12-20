# ADR 029: Cases are worked in an EHR-launched app; the requirement check runs at order entry

**Status:** Accepted (owner, 2026-12-20; deployment design step 1,
[`docs/deployment/01-intended-use.md`](../deployment/01-intended-use.md)).

**Context.** The owner wants the system to work the way a hospital runs prior authorization.
Authorization staff work in EHR work queues, and a separate application they must log into tends not to
be used. The spec planned the existing Power Apps app as the user interface (ADR 015). Whether prior
authorization or documentation is needed is decided when the order is placed, today often from payer
rule tables that staff maintain.

**Options considered.** (a) Power Apps only, as in the spec. (b) An app launched from inside the EHR in
the patient's context, plus a check at order entry, with Power Apps dropped. (c) As (b), with Power Apps
kept as the authorization team's queue and KPI dashboard.

**Decision.** (c).
- **Working a case:** an app launched from the EHR in the patient's context using
  [SMART App Launch](https://hl7.org/fhir/smart-app-launch/).
- **At order entry:** a [CDS Hooks](https://cds-hooks.hl7.org/) service answers whether prior
  authorization, documentation only, or nothing is required, from the versioned policy packs (the
  pack lookup of ADR 018 extended with that answer). This is the hospital's own rule table in
  machine-readable form; it is not a payer's CRD service.
- **Results:** written back to the EHR (as a FHIR Task or document; the form is decided in deployment
  step 2).
- **Team view:** Power Apps stays as the queue and KPI dashboard, reaching the API as in ADR 015.
- **In this project** the EHR is the HAPI FHIR server with synthetic patients and a SMART launch
  simulator; no real EHR is connected.

**Consequences.**
- A new front end (the SMART app) and a CDS Hooks endpoint join the components of ADR 021.
- The Power Apps integration (spec phase 5) narrows to the dashboard.
- Every requirement answer needs a primary source (for example the CMS Required Prior Authorization
  List); answers for a synthetic Medicare Advantage plan are labelled synthetic.
- The details (launch simulator, write-back form, how the dashboard reads status) are settled in
  deployment step 2, before any of it is built.
