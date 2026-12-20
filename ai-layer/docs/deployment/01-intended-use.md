# Deployment design, step 1: intended use, users and scope

Status: **approved by the owner, 2026-12-20** (recorded in ADR 029 and the 2026-12-20 amendments to
ADRs 007, 009, 015 and 021). Part of the hospital-deployment design (six steps:
intended use → workflow and integration → data contracts → safety, evaluation and governance →
security → pilot and rollout). Each step constrains the next, so this one is settled first.

Owner decisions this draft builds on (2026-12-20): staff work cases in an app launched from the EHR,
with Power Apps kept as the authorization team's queue and KPI dashboard; the v1 pilot is CPAP (sleep
medicine) with facet joint interventions as the second pack; Stage A of the extraction plan continues
while this design is written.

## 1. Intended use

> A decision-support tool for hospital and health-system authorization staff. For an outpatient order,
> it reports whether the payer requires prior authorization or only documentation, extracts the
> supporting evidence from the chart and from outside records (including scanned faxes), checks it
> criterion by criterion against the payer's written coverage criteria, and lists what is missing or
> unclear, citing the exact source text for every finding. It drafts the documentation answers and a
> submission package for a person to review, correct and approve. It makes no clinical or coverage
> decisions, sends nothing to a payer on its own, and every output can be checked against its cited
> source.

Why each part is there:
- **"Reports whether prior authorization or only documentation is required":** this is the first
  decision authorization staff make, and the answer differs by payer for the same service (see the
  pilot below). Answers come only from sourced rules (CMS lists, published plan policies), never
  invented.
- **"Outside records, including scanned faxes":** external records, such as an outside sleep study,
  often arrive as scanned PDFs; ingestion with OCR is already built for this (Phase 2).
- **"Citing the exact source text":** every finding carries document, page and quote (built, Phase 3),
  so a reviewer can check the basis of each output rather than trust it.
- **"A person reviews, corrects and approves":** nothing leaves the hospital without human approval;
  clinical judgment stays with clinicians (existing attestation design, ADR 012).
- **Regulatory framing:** unchanged from ADR 009. The intended use is administrative support, and
  whether a deployment fits the statutory exclusion is a regulatory judgment this project does not
  make.

## 2. Users and what each needs

| User | Role in the workflow | What the tool gives them |
|---|---|---|
| Authorization specialist (primary, usually non-clinical) | Works the queue; assembles and sends requests | Whether auth is needed; criterion-by-criterion status with quotes; a gap list saying what to request; a draft package to review |
| Utilization review (UR) nurse | Handles clinical gaps, requests for more information, denials | The same view, focused on unclear and missing criteria and their policy text |
| Ordering clinician | Adds missing documentation; attests the final answers | A short list of what is missing and why it matters; an attestation step |
| Physician (peer-to-peer) | Joins only for peer-to-peer calls | The evidence summary for the case (no separate feature in v1) |
| Authorization team lead | Oversees volume and turnaround | Queue status and KPIs in Power Apps |
| IT / integration team | Deploys and connects it | Documented EHR (FHIR) contracts, configuration, runbooks |
| AI governance committee | Approves and monitors | Intended use, validation results, monitoring plan, error reports |

Not users: payers, patients. The physician peer-to-peer and the nurse roles mean the tool must show
its reasoning in plain terms, not scores.

## 3. Where it runs

- **Working a case:** an app launched from inside the EHR in the patient's context, using the SMART
  App Launch framework ([HL7 SMART App Launch](https://hl7.org/fhir/smart-app-launch/)). Reason:
  staff live in EHR work queues; a separate login is the usual adoption failure.
- **At order entry:** a check that fires when the order is placed, using CDS Hooks
  ([HL7 CDS Hooks](https://cds-hooks.hl7.org/)), answering "is prior auth or documentation
  required?". Reason: this is the moment the decision is made today, often from staff-maintained
  payer rule tables; here the table is the versioned policy pack.
- **Results back in the EHR:** written back as a FHIR Task and document
  ([FHIR R4 Task](https://hl7.org/fhir/R4/task.html)) so the result can appear where staff work.
  Whether a real EHR lists such a Task in its queues, or allows the write at all, depends on the vendor
  (corrected 2026-12-20; see step 2, D2.5).
- **Team view:** the existing Power Apps app stays as the authorization team's queue and KPI dashboard.
- **In this project** a real EHR is replaced by the HAPI FHIR server with synthetic patients and a
  SMART launch simulator; no real EHR, payer or patient is involved.

## 4. Scope of v1

**In scope**
- Requirement lookup at order entry (prior auth required / documentation only / not required), from
  the versioned policy packs.
- Evidence extraction and criterion checks for outpatient medical-benefit services (built: extraction;
  next: check types and gap list, Stage A).
- Gap list and reviewer summary; clinician attestation.
- A draft submission package for human approval (FHIR-based, after the FHIR layer exists).
- The pended / request-for-more-information loop: a payer's request is checked against the case and
  the gap check re-runs when documents are added.
- Case status and deadline tracking for each request.

**Out of scope for v1, and why**
- Eligibility (X12 270/271): read the Coverage resource from the EHR; a real eligibility check is a
  separate hospital system.
- Automatic submission (X12 278, payer PAS API): the tool drafts; a person sends through the
  hospital's existing channel.
- Payer review and decisions: provider-side tool.
- Inpatient admissions and concurrent review: different workflow (notification within days,
  day-by-day review); revisit after the outpatient pilot.
- Prescription-drug prior auth (pharmacy benefit): out of scope in the spec.
- Auth number, approved units and validity dates on the claim: they belong to the order and billing
  record; the Power Apps case record can hold them.
- Denial-risk prediction: cannot be trained or validated honestly on synthetic data.
- Appeal letter drafting: a later option, only with an evaluation plan (on synthetic data the honest
  measure is "every statement cites evidence"; there is no gold letter).

## 5. Pilot scope

| Pack | Payer context | What the tool reports | Source |
|---|---|---|---|
| CPAP for obstructive sleep apnea (sleep medicine), initial coverage | Original Medicare | No prior authorization: CPAP (E0601) is not on the DMEPOS Required Prior Authorization List; documentation is still checked against NCD 240.4 | [Required Prior Authorization List, updated 2026-07-29](https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/dmepos/downloads/dmepos_pa_required-prior-authorization-list.pdf) |
| Same | A Medicare Advantage plan (synthetic, no real plan named) that requires prior auth for CPAP | Prior auth required; the plan must follow the same NCD/LCD criteria (internal criteria only where Medicare's are not fully established) | [CMS-4201-F fact sheet](https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f) |
| Facet joint interventions (second pack) | Original Medicare, hospital outpatient department | Prior auth required (since 2023-07-01) | [CMS: prior authorization for certain hospital OPD services](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services) |

The facet joint pack waits until its LCD text is traced (generality rule 8). The Medicare Advantage
plan is synthetic: the project claims no real payer's policy.

## 6. How success would be measured

- **In this project (synthetic data):** extraction and criterion quality (precision, recall, F1,
  false-"met" rate, correct "not found"), evidence-quote correctness, processing time per case.
- **In a real pilot only, not claimable here:** turnaround time, touches per case, first-pass approval
  rate, denial rate, authorization-related claim denials. They need real payer outcomes; they go in
  the monitoring plan (step 4), not in results.
- **Rollout pattern:** shadow mode first (the tool runs and is compared with staff work; staff do not
  see its output), then assisted mode. Detailed in step 6.

## 7. What changes if this is approved

- **ADR 009:** amended. CDS Hooks (internal requirement lookup) and a draft submission package come
  into scope; automatic submission and payer decisions stay out.
- **ADRs 015 and 021, and spec phase 5:** the case-working screen moves to an EHR-launched app; Power
  Apps becomes the queue and KPI dashboard.
- **README and root README:** CPAP described as documentation readiness against Medicare coverage
  criteria, with prior auth where a payer requires it; a scope section mapping the hospital flow.
- **Plan, Stage B:** rebuilt around this design (requirement lookup with pack selection first).
- Stage A of the extraction plan is unaffected.

## Open questions for step 2 (workflow and integration)

1. Which SMART launch simulator and which FHIR server setup to use locally (proposal in step 2).
2. Write-back form: FHIR Task, DocumentReference, or both.
3. How the Power Apps dashboard gets case status: through the API (ADR 015) as today.
