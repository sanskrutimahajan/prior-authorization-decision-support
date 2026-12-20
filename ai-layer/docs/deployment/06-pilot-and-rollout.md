# Deployment design, step 6: pilot and rollout

Status: **approved by the owner, 2026-12-20**, with recommended decisions 1-4 (recorded in ADR 034).
This completes the six-step deployment design. The last of the six design steps; builds on steps 1 to 5
(approved; ADRs 029 to 033), especially the shadow-then-assisted rule and change control (ADR 032). It
describes how a hospital would introduce the system, who owns what, how staff are trained, how
policies are kept current, how success is judged, and how the system is switched off if needed. Numbers
that depend on the site (weeks, case counts) are left as parameters for the site to set; none are
invented here.

**What this project can and cannot do.** This repository has no hospital site, real users or real payer
responses. It can deliver the design, the governance documents, validation on synthetic data, and a
runnable local simulation of the whole workflow. The phases below are the plan a site would follow;
this project does not claim to have run them.

## 1. Pilot scope

- **Service line:** sleep medicine, CPAP initial coverage (pack `medicare/dme-mac/cpap`).
- **Payers:** Original Medicare (documentation check only; no prior authorization for E0601) and one
  Medicare Advantage plan that requires prior authorization (synthetic in this project; at a site, a real
  plan whose published policy is traced into the pack like any other source).
- **Users:** a small group of authorization specialists and UR nurses, the ordering sleep-medicine
  clinicians, and the authorization team lead.
- **Reason:** one service line and two payer contexts exercise every part of the workflow (the
  requirement answer differs by payer, the criteria are the same) while keeping the pilot small enough to
  review closely.

## 2. Phases, with entry and exit criteria

| Phase | What happens | Enter when | Leave when |
|---|---|---|---|
| P0 Readiness | Governance review; local validation on the site's own past requests; integration tests in the site's EHR test environment; security review and agreements; training; downtime procedure rehearsed | Intended use, validation report and monitoring plan written (ADR 014) | Governance approves; every "to verify" item (section 7) is resolved for this site's EHR; local validation meets the metric targets |
| P1 Shadow | The system runs on real orders; staff do not see its output; results compared with staff work; weekly audit sample | P0 complete | The exit criteria of ADR 032: minimum cases per pack and payer (site parameter), audited false-"met" within target, no open safety-relevant reports, governance sign-off |
| P2 Assisted, small group | A few specialists see outputs; staff remain responsible for every decision and submission | P1 exit criteria met | Agreed period completed (site parameter); monitoring within thresholds; staff feedback reviewed |
| P3 Assisted, whole pilot service line | All pilot users see outputs | P2 complete | Pilot review: decide to continue, expand or stop |
| P4 Expand | A new payer or pack (next: facet joint interventions in hospital outpatient departments, once its LCD is traced) | Pilot review decides to expand | Each new pack or payer passes its own shadow phase *(decision 1)* |

**Step back at any phase** if the audited false-"met" rate exceeds its target, a safety-relevant error is
confirmed, or outages disrupt work: return to the previous phase (or to manual work) until the cause is
fixed and the fix passes change control.

## 3. Roles

| Role | Responsibility |
|---|---|
| Clinical sponsor (sleep-medicine physician lead) | Clinical questions about criteria; signs off clinical content of packs |
| Operational owner (authorization team manager) | Workflow, staffing, training, day-to-day decisions; runs the downtime procedure |
| Policy owner | Watches policy sources and keeps packs current (section 5); prepares new pack versions through change control |
| System owner | Releases, change control, regression evaluations, rollback (ADR 032) |
| UR nurse auditors | The weekly random audit of "met" findings and triage of error reports |
| AI governance committee | Approves phase changes, documents and output-affecting changes (ADR 014) |
| Privacy / security officer | Risk analysis, access reviews, audit-log reviews (ADR 033) |
| IT / integration team | EHR configuration (launch, order-entry hook, write-back, scopes), infrastructure, monitoring |

## 4. Training

Before P2, each user group learns, in its own terms:
- that the system never decides: it reports documentation status with sources, and the person decides;
- how to read a finding: the quote, the page image beside it, and the policy sentence it supports;
- what "unclear" and "cannot determine" mean and what to do with them;
- what attestation means (clinicians): attesting to the answers as reviewed, not to the system;
- how to correct an answer (a reason is required) and how to report a problem;
- the downtime procedure.

**Reason:** automation bias (step 4, hazard H8) is reduced most by knowing what to check; training on
the quotes and page images is the practical form of "independent review of the basis".

## 5. Keeping policies current

- **Sources the policy owner watches:** CMS's DMEPOS Required Prior Authorization List, CMS's hospital
  outpatient prior-authorization page, NCD and LCD revisions in the Medicare Coverage Database, and the
  published policies of each Medicare Advantage plan in scope.
- **Cadence** *(decision 2)*: a scheduled check of every source (site parameter, for example monthly) and
  an immediate review whenever a source announces a change.
- **On a change:** a new pack version with the new snapshot, sources and effective dates; regression on
  the frozen dev set; governance approval; release. Old versions stay for cases whose date of service
  falls in their effective period (ADR 018 selects by date of service).

## 6. Measuring success

- **Safety:** audited false-"met" rate (weekly sample), confirmed error reports, override rate per
  criterion (step 4 monitoring plan).
- **Use:** share of pilot orders whose case is opened in the case app; "unclear" and "cannot determine"
  rates; staff feedback.
- **Operations** (need real payer responses): turnaround time, touches per case, first-pass approval
  rate, denial rate, authorization-related claim denials.
- **Baseline** *(decision 3)*: the operational measures are recorded for the pilot service line before go
  live, over a period at least as long as the assisted phase they are compared with, so that a change can
  be attributed to the pilot rather than to seasonal or payer changes.
- None of these can be measured in this project; they are the plan for a site.

## 7. Items to verify at a site before P1

From steps 2, 3 and 5: the EHR's behaviour when the order-entry check fails or is slow; whether it
accepts third-party write-back and lists the Task in its queues; order context through `fhirContext`;
FHIR subscription delivery (or polling); supported SMART scopes for the case app and Backend Services;
the Coverage payer-type codes it uses; the LOINC codes its document types carry; the gateway token
pass-through for Power Apps; and the site's agreements covering Power Apps traffic.

## 8. Switching it off

If the pilot stops, the site removes the order-entry hook registration and the case app's launch
configuration, revokes the system's EHR credentials, stops write-back, and keeps or deletes stored case
data and audit logs according to its retention policy. Staff continue the manual process they used in
downtime. **Reason:** a pilot that cannot be ended cleanly is harder to approve.

## 9. What this project delivers for rollout *(decision 4)*

- **Recommended:** a runnable local demonstration of the whole workflow on the simulator (order signed,
  order-entry card, background check, work item, case app, attestation, package, payer response, dashboard),
  driven by synthetic cases from both payers, plus a rollout playbook assembled from sections 2 to 8.
- **Reason:** the demonstration shows the integration actually works end to end, which the design
  documents alone cannot; the playbook is what a site would use.
- **Alternative:** design documents only (cheaper, but nothing proves the pieces fit together).

## 10. Owner decisions for this step

| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | New packs and payers | Each goes through its own shadow phase | Criteria, documents and payer rules differ; quality on CPAP says little about a new pack |
| 2 | Policy update cadence | Scheduled check of every source (site sets the interval) plus immediate review on announced changes | Policies and prior-authorization lists change; stale packs are hazard H6 |
| 3 | Operational baseline | Measured before go live, over at least the length of the assisted phase | Changes can then be attributed to the pilot |
| 4 | Rollout deliverable of this project | A runnable local end-to-end demonstration plus a rollout playbook | Proves the integration works; gives a site a usable plan |

## 11. What changes if this is approved

- A final deployment-design ADR records sections 2, 3, 5, 8 and 9.
- Stage B of the plan gains the end-to-end demonstration and the playbook as its closing items.
- The README roadmap is updated to the hospital-deployment plan.
- The six-step deployment design is complete; building continues with Stage A (dev run, scoring,
  tuning, checks, test run) and then Stage B in order.
