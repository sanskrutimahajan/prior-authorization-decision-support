# Case workflow

Status: agreed design, updated 2026-12-20 for hospital deployment (ADRs 029, 030;
[step 2](deployment/02-workflow-integration.md)); not built yet. Components are in
[architecture.md](architecture.md). Staff work cases in the case app launched from the EHR; the
authorization team lead watches the queue on the Power Apps dashboard. Every user action is an API call;
the API checks the user's role, records the action in the audit log, and queues checks for the worker in
the PostgreSQL job table (ADR 021, 023). The system never approves, denies or sends anything to a payer
(ADR 009).

## Users

| Role | Does in this workflow |
|---|---|
| Authorization specialist | Reviews drafts, edits answers, requests missing documentation, re-checks, sends cases for attestation, assembles and sends the package, records submission and payer responses |
| UR nurse | Works clinical gaps, payer requests for more information and denials |
| Clinician (ordering clinician) | Adds missing documentation to the chart, edits answers, attests |
| Authorization team lead | Watches queue, deadlines and KPIs (Power Apps, read-only) |
| Worker (system component, not a user) | Runs checks, saves drafts, writes results back to the EHR; reached only through the job table |

How users and roles are identified across the EHR launch and Power Apps is decided in deployment step 5
(security). Only clinicians can attest (ADR 013).

## Statuses

```mermaid
stateDiagram-v2
  [*] --> Checking: signed order saved (one case per order)
  Checking --> Drafted: worker finishes
  Checking --> CheckFailed: worker error or timeout
  CheckFailed --> Checking: specialist retries
  Drafted --> Checking: specialist re-checks
  Drafted --> NeedsInfo: specialist requests documentation
  NeedsInfo --> Checking: specialist re-checks after documentation is added
  Drafted --> ReadyForAttestation: specialist sends on
  ReadyForAttestation --> Attested: clinician attests
  Attested --> Submitted: specialist sends the package and records it
  Submitted --> Approved: payer approves (auth number recorded)
  Submitted --> PendedByPayer: payer asks for more information
  PendedByPayer --> Checking: documents added, re-check
  Submitted --> Denied: payer denies (recorded)
  Approved --> [*]
  Denied --> [*]
```

| Status | Entered when | Who acts next | API call |
|---|---|---|---|
| Checking | Signed order saved (notification or polling), or a re-check or retry requested | Worker | new-order notification, `POST /cases/{id}/recheck` |
| Drafted | Check finished | Specialist reviews | (worker) |
| Needs info | Specialist requests missing documentation | Clinician adds it to the chart (EHR / FHIR server), then the specialist re-checks | `POST /cases/{id}/request-info` |
| Ready for attestation | Specialist sends the case on | Clinician | `POST /cases/{id}/submit-for-attestation` |
| Attested | Clinician attests (answers final, read-only) | Specialist assembles the draft package | `POST /cases/{id}/attest` |
| Submitted | Specialist sent the package through the hospital's channel and recorded it | Payer (outside the system) | `POST /cases/{id}/submission` |
| Pended by payer | Payer asked for more information | Specialist / UR nurse record the request and get documents | `POST /cases/{id}/payer-response` |
| Approved | Payer approved | Nobody: authorization number, units and validity dates recorded | `POST /cases/{id}/payer-response` |
| Denied | Payer denied | Recorded; appeals are out of scope for v1 | `POST /cases/{id}/payer-response` |
| Check failed | Worker error or timeout | Specialist retries | (worker) |

## Rules

1. **Only a clinician can attest.** Attesting records the clinician, the time and the hash of exactly what
   was attested (ADR 012, 013).
2. **A re-check runs the whole case and saves a new version.** It never overwrites an answer a person
   edited or entered; the new suggestion is shown beside it.
3. **Every edit needs a reason** (`PATCH /cases/{id}/answers/{criterion}`). Each answer keeps its origin:
   auto-filled, edited or manual, encoded with the DTR `information-origin` extension (ADR 012). Edits and
   their reasons feed error analysis.
4. **Attested cases cannot be edited.** The API refuses edits to an attested case; a change needs a new
   case version.
5. **Every view, edit and attestation is logged** (who, which patient, what, when) in an append-only audit
   log, separate from application logs (ADR 013). `GET /cases/{id}/audit` shows it, restricted by role.
6. **The result is documentation readiness**, never a coverage decision: `documentation complete` or
   `documentation incomplete`, plus a gap list of what to request from the clinician.
7. **One case per order.** Repeated notifications, retries and re-checks update the same case and add a
   version; nothing is duplicated (ADR 030).
8. **Deadlines.** Each case shows an internal target and, once submitted, the payer's decision due date
   from the pack's sourced payer rules (CMS-0057-F timeframes for Medicare Advantage, Medicaid and CHIP;
   the CMS OPD program's timeframes for Original Medicare hospital outpatient services; none for
   documentation-only cases). Overdue cases are flagged on the dashboard (ADR 030).
9. **A payer's request for more information** is recorded with the criteria it concerns (the specialist
   confirms the match); when new documents arrive the check re-runs and the gap list shows what is still
   missing (ADR 030).
10. **Downtime.** If the system is unavailable, orders and the EHR's queue are unaffected and staff work
    manually as today; queued checks resume afterwards (ADR 030).

## What each role sees

- **Specialist:** the work queue by status (`GET /cases?status=`); per case, one row per criterion with the
  verdict (met / missing / unclear), the quoted evidence with its document, the policy reference, the
  answer's origin and which extraction path produced it (structured or narrative); the gap list; the
  version history.
- **Clinician:** cases waiting for attestation and cases needing information, with the gap list and why each
  item matters for coverage (the criterion's policy reference).
- **Revenue-cycle / UR lead:** queue status, "unclear" and override rates, turnaround time. How this view is
  delivered is not decided yet.

## Open questions (not decided)

1. Can a clinician send a case in "Ready for attestation" back to the specialist or to "Needs info"?
2. Does editing a case in "Ready for attestation" return it to "Drafted"? (Otherwise the content no longer
   matches what the clinician would attest.)
3. How is a new version of an attested case created, and how is it linked to the old one?
4. For the demo, how does the clinician add documentation to the FHIR server during "Needs info"?
5. ~~Where the team lead's metrics are shown~~ Decided 2026-12-20: the Power Apps dashboard, read-only
   over the API (ADR 030).
6. After a payer's request leads to new or changed answers, does the clinician re-attest the whole case or
   only the changed answers? (Attested cases cannot be edited, so a new version is created either way.)
