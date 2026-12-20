# Case workflow

Status: agreed design, 2026-11-19; not built yet. Components are in [architecture.md](architecture.md).
Users work in the Power Apps app, which calls the API through the custom connector and the on-premises data
gateway (ADR 015). Every user action is an API call; the API checks the user's role, records the action in
the audit log, and queues checks for the worker in the PostgreSQL job table (ADR 021, 023). The system never
approves, denies or submits (ADR 009).

## Users

| Role | Does in this workflow |
|---|---|
| Prior-auth specialist | Creates cases, reviews drafts, edits answers, requests missing documentation, re-checks, sends cases for attestation |
| Clinician (ordering clinician) | Adds missing documentation to the chart, edits answers, attests |
| Worker (system component, not a user) | Runs checks and saves drafts; reached only through the job table |

Roles come from Microsoft Entra app roles in the user's token (ADR 024). Only clinicians can attest (ADR 013).

## Statuses

```mermaid
stateDiagram-v2
  [*] --> Checking: specialist creates case
  Checking --> Drafted: worker finishes
  Checking --> CheckFailed: worker error or timeout
  CheckFailed --> Checking: specialist retries
  Drafted --> Checking: specialist re-checks
  Drafted --> NeedsInfo: specialist requests documentation
  NeedsInfo --> Checking: specialist re-checks after documentation is added
  Drafted --> ReadyForAttestation: specialist sends on
  ReadyForAttestation --> Attested: clinician attests
  Attested --> [*]
```

| Status | Entered when | Who acts next | API call |
|---|---|---|---|
| Checking | Case created, or a re-check or retry requested | Worker | `POST /cases`, `POST /cases/{id}/recheck` |
| Drafted | Check finished | Specialist reviews | (worker) |
| Needs info | Specialist requests missing documentation | Clinician adds it to the chart (EHR / FHIR server), then the specialist re-checks | `POST /cases/{id}/request-info` |
| Ready for attestation | Specialist sends the case on | Clinician | `POST /cases/{id}/submit-for-attestation` |
| Attested | Clinician attests (final, read-only) | Nobody: exported for submission outside this system | `POST /cases/{id}/attest`, then `GET /cases/{id}/questionnaire-response` |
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
5. Where the revenue-cycle / UR lead's metrics are shown (an API endpoint, or a report reading the database).
