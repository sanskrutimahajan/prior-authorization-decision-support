# ADR 030: Workflow and integration with the EHR

**Status:** Accepted (owner, 2026-12-20; deployment design step 2,
[`docs/deployment/02-workflow-integration.md`](../deployment/02-workflow-integration.md), which holds the
full reasoning, alternatives and checks for each point).

**Context.** ADR 029 placed case work in an EHR-launched app with a requirement check at order entry.
This ADR records how the pieces connect so that a hospital could run the workflow end to end: order,
check, documentation, attestation, package, payer response.

**Decision.**
1. **Order-entry check is a lookup only** (CDS Hooks `order-sign`): payer from coverage, service code
   from the draft order, the matching pack's answer (prior authorization / documentation only / not
   required) with its source, and a SMART link to the case app. No LLM in this path; target under one
   second (our target). The order proceeds without a card if the service is slow or down (EHR behaviour
   to verify).
2. **The documentation check runs in the background when a signed order is saved** (FHIR Subscription
   to the API, polling as the fallback until HAPI's delivery is verified), and on demand from the app.
3. **One case per order:** repeated notifications, retries and re-checks update the same case and add a
   version; nothing is duplicated.
4. **Case app:** SMART EHR launch with the patient and the order in context (order through
   `fhirContext`, to verify; fallback: read it from the work item); a server-rendered web app served by
   the Python API as a confidential client.
5. **Write-back:** a FHIR Task for the order and a DocumentReference with the reviewer summary;
   QuestionnaireResponse later with the FHIR layer. EHR support for third-party writes and for listing
   such Tasks in its queues is to verify per EHR; fallback: the work item lives in the case app and
   dashboard with a link in the EHR.
6. **Statuses after attestation:** Submitted (sent outside the system and recorded), Pended by payer,
   Approved, Denied; each case shows an internal target and the payer's decision due date from sourced
   payer rules (CMS-0057-F timeframes for Medicare Advantage, Medicaid and CHIP; the CMS OPD program's
   timeframes for Original Medicare hospital outpatient services; none for documentation-only cases).
7. **Request for more information:** the specialist records the payer's request and confirms which
   criteria it concerns; new documents re-run the check and the gap list shows what is still missing.
8. **One record:** authorization number, approved units, validity dates and payer reference are stored
   in the case store with the audit log; Power Apps shows them read-only through the API.
9. **Downtime:** orders and the EHR's own queue are unaffected; staff work manually as today; jobs
   resume from the job table.
10. **Local simulation:** HAPI FHIR as the EHR's FHIR store, the open-source SMART Launcher as the EHR
    launch simulator, plus the existing API, worker, PostgreSQL, Ollama and Phoenix.

**Consequences.**
- New components to build in Stage B: the pack lookup with the authorization answer, the CDS Hooks
  service, the subscription or polling handler, the case API and worker, FHIR write-back, the case app,
  statuses and deadlines, and the Power Apps dashboard over the API.
- Each "to verify" item is checked against its primary source or by test before its part is built.
- How the EHR-launch identity and Power Apps' Entra ID map to one set of users and roles is decided in
  deployment step 5 (security), before either is built.
