# Deployment design, step 3: data contracts

Status: **approved by the owner, 2026-12-20**, with recommended decisions 1-4 (recorded in ADR 031). Builds on steps 1 and 2 (approved; ADRs 029, 030).
Defines exactly what data the system reads from and writes to the EHR, which code systems and versions
it uses and where each code comes from, what a policy pack must declare for the requirement lookup, and
how the synthetic data is loaded into the simulated EHR. Items marked **to verify** are checked against
their primary source before the part that depends on them is built.

## 1. Standards and versions

| Item | Decision | Reason |
|---|---|---|
| FHIR | R4 (4.0.1) | Already decided (ADR 010); what US Core 6.1.0 and HAPI FHIR's R4 server use |
| US Core | **6.1.0** *(owner decision 1)* | Under ONC's HTI-1 rule, USCDI v3 is the only USCDI version for certified health IT from 2026-01-01, and US Core 6.1.0 is the guide adopted for it ([ONC HTI-1](https://healthit.gov/regulations/hti-rules/hti-1-final-rule/)), so it is what certified EHRs are expected to support today. Newer US Core versions exist (current publication 9.0.0); a 2024 proposal to expire 6.1.0 in 2028 was not confirmed as final |
| SMART App Launch | 2.2.0 | Decided in step 2 (ADR 030) |
| CDS Hooks | 2.0.1 | Decided in step 2 (ADR 030) |
| DTR (Questionnaire, QuestionnaireResponse) | Still open (2.0.0 recommended by CMS vs 2.2.0 current) | Needed only for Stage B item 9; asked then |

## 2. What the system reads from the EHR

Minimum necessary: each read is limited to the patient and order in question, and documents to each
criterion's declared types and look-back window (CLAUDE.md invariant; the windows go in `checks.yaml`,
ADR 028).

| Resource (US Core 6.1.0 profile) | Fields used | Used for |
|---|---|---|
| Patient | id, identifier (MRN), birthDate | Linking; age at the date of service (CPAP-00) |
| Coverage ([US Core Coverage](http://hl7.org/fhir/us/core/STU6.1/StructureDefinition-us-core-coverage.html)) | status, beneficiary, payor, type, class (plan), period | Which payer and plan apply: the requirement lookup key (ADR 018) |
| ServiceRequest | id, identifier, status, intent, code, subject, requester, authoredOn, occurrence[x] | The service code and date of service (lookup key); the order the case belongs to (one case per order, ADR 030) |
| DocumentReference | id, type, date, author, content.attachment (contentType, data or url) | The documents ingested and checked (built pipeline: PDF → page text → extraction) |
| Practitioner | id, name | Display names for requester and author |
| Organization | id, identifier, name | The payer named on Coverage |
| Condition, Observation | (structured path, Stage B item 9) | Coded diagnoses and results, read before the LLM (ADR 011); contract written with that item |

The date of service is ServiceRequest.occurrence[x] when present, otherwise authoredOn (reason: an
order may be placed before it is scheduled; the lookup needs a date either way). If either the payer
or the service code is missing, the lookup answers "cannot determine" and says which field is
missing; it never guesses a pack (ADR 018: zero or several matches fail loudly).

## 3. What the system writes to the EHR

| Resource | Fields | Notes |
|---|---|---|
| Task (work item for the order) | status, intent, code, focus (the ServiceRequest), for (the Patient), owner, businessStatus (documentation complete / incomplete / cannot determine), authoredOn, lastModified, output (the summary DocumentReference) | One Task per order, updated by re-checks (ADR 030). Task.code and businessStatus use a project code system (section 4) |
| DocumentReference (reviewer summary) | status, type, subject, date, author (the system as a Device or Organization, **to decide in step 5**), content.attachment (PDF and Markdown), context.related (the ServiceRequest) | The type code for "documentation review summary" is **to choose**: a fitting LOINC document code if one exists, else the project code system |
| QuestionnaireResponse | (Stage B item 9) | After the DTR version decision |

Write-back permissions differ by EHR and are **to verify** per EHR (step 2, D2.5); the fallback is
that the work item lives in the case app and dashboard.

## 4. Code systems and their sources

| What | Code system | Codes used now | Source |
|---|---|---|---|
| CPAP device | HCPCS Level II | E0601 "Continuous positive airway pressure (CPAP) device" | [CMS Master List entry for E0601](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/medical-review-and-education/master-list-dmepos-items-potentially-subject-conditions-payment/e0601); coding table of [LCD L33718](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=33718); [policy article A52467](https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleId=52467). This closes the open "E0601 is unsourced" item |
| Facet joint procedures (second pack) | CPT | The codes on the CMS OPD list, recorded as codes only | [CMS OPD page](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services). CPT descriptions are copyright of the American Medical Association, and use outside CMS programs needs a separate AMA agreement ([CMS copyright notices](https://www.cms.gov/files/document/copyright-guidelines-cpt-cdt-nubc-code-sets-all-years.pdf)). Decision 3: codes only, no CPT descriptions, with the AMA notice |
| Diagnoses written into synthetic records | ICD-10-CM | G47.33, G47.30, I10, I25.10, Z86.73 (already in the generated documents) | The official ICD-10-CM code files, **to cite** when the structured path is built |
| Sleep study report document | LOINC | 28633-6 "Polysomnography (sleep) study" | [LOINC 28633-6](https://r.details.loinc.org/LOINC/28633-6.html?sections=Comprehensive). Whether a home sleep apnea test report uses the same code is **to verify** |
| Other document types (office note, problem list, order, follow-up) | LOINC | **To choose and cite** from loinc.org before loading | Each code is looked up, not recalled |
| AHI / RDI as structured results (Stage B item 9) | LOINC | Candidates: 90563-8 obstructive apnea hypopnea index, 90566-1 respiratory disturbance index (AASM polysomnography panel 90568-7); 69990-0 apnea hypopnea index 24 hour | [LOINC 90563-8](https://loinc.org/90563-8), [90566-1](https://loinc.org/90566-1), [90568-7](https://loinc.org/90568-7), [69990-0](https://loinc.org/69990-0). Which one a given EHR uses varies; decided with the structured path |
| Payer type on Coverage | The value set US Core 6.1.0 binds to Coverage.type | Original Medicare vs Medicare Advantage | Binding and exact codes **to verify** on the US Core Coverage profile page before loading |
| Project-defined codes (Task code, business status, summary document type if no LOINC fits) | A project code system with its own URI | prior-auth documentation review; complete / incomplete / cannot determine | Defined in the repo, not presented as a standard |

## 5. What a policy pack must declare for the requirement lookup

A new pack file, `pack.yaml`, holds the lookup metadata (reason: pack selection, ADR 018, needs it;
generality rule 1 lists effective dates and service codes as pack content). Every requirement answer
carries its source.

```yaml
pack_id: medicare/dme-mac/cpap/v1.2
service:
  codes: [{system: HCPCS, code: E0601, source: <CMS Master List URL>}]
effective: {from: <date the policy text in policies/ applies from>, to: null}
payer_rules:
  - payer: original-medicare            # matched from Coverage (type, payor)
    requirement: documentation_only     # prior_authorization | documentation_only | not_required
    source: <CMS DMEPOS Required Prior Authorization List URL, checked 2026-12-20>
  - payer: synthetic-ma-plan            # labelled synthetic everywhere it appears
    requirement: prior_authorization
    criteria_basis: Medicare NCD/LCD    # source: CMS-4201-F fact sheet
    decision_timeframes: {expedited_hours: 72, standard_days: 7}   # source: CMS-0057-F FAQ
    synthetic: true
```

The exact schema is fixed when Stage B item 1 is built; the contract here is what it must carry: service
codes with sources, effective dates, and per-payer requirement answers with sources and, where they
apply, decision timeframes.

## 6. Loading the synthetic data into the simulated EHR

- **Decision:** a harness script turns each case into one FHIR transaction bundle and loads it into the
  HAPI FHIR server: Patient (from the Synthea roster), Coverage and payer Organization, Practitioners,
  the ServiceRequest (E0601, the case's order date), and one DocumentReference per PDF with the PDF as
  attachment data. Resources use conditional create by identifier, so reloading never duplicates.
- **Payers in the dataset** *(owner decision 2)*: each case gets one Coverage, Original Medicare or the
  synthetic Medicare Advantage plan, assigned 50/50 by seed and balanced within dev and test. The
  criterion labels do not change (both payers use the same criteria); the requirement answer differs,
  which is what the lookup is evaluated on. This adds files and gives the dataset a new version
  (`cpap-ds-v3.2`, after the `v3.1` answer-key change from ADR 027); PDFs and split stay identical.
- **Never loaded:** answer keys and anything evaluator-only (CLAUDE.md invariant). The EHR holds only
  what a real chart would hold.
- **Validation** *(owner decision 4)*: every bundle is checked against the US Core 6.1.0 profiles with
  the HL7 FHIR Validator (open-source Java tool) before loading. **To verify:** the validator's current
  download, licence and run time on this laptop; it runs as an offline step, not in every CI run, if it
  is too slow.
- **Reason:** the pipeline should read data the way it would from an EHR, so the FHIR read code carries
  over; validation catches contract errors before they reach the pipeline.
- **Alternatives:** keep reading files only (the FHIR path would be untested); hand-write a few bundles
  (does not scale to 192 cases or exercise the payer mix).

## 7. Owner decisions for this step

| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | US Core version | 6.1.0 | What certified EHRs are expected to support from 2026-01-01 under HTI-1 |
| 2 | Payers in the synthetic data | 50/50 Original Medicare and the synthetic Medicare Advantage plan, balanced in dev and test | Exercises the requirement lookup without changing criterion labels |
| 3 | CPT for the facet joint pack | Codes only from the CMS list, no descriptions, AMA notice shown | Descriptions need an AMA agreement outside CMS programs |
| 4 | FHIR validation | HL7 FHIR Validator against US Core 6.1.0 before loading (offline step if slow) | Catches contract errors early |

## 8. What changes if this is approved

- CLAUDE.md: the open "US Core version" question is answered (if decision 1 is approved); E0601 is
  sourced.
- `docs/architecture.md` open items: the E0601 item is closed; the "to verify" list gains the Coverage
  payer-type binding, the HSAT document code and the validator check.
- A new ADR records the data contracts (sections 1 to 6).
- Stage B item 1 (pack lookup) builds `pack.yaml` from section 5; item 2 (FHIR data loading) builds
  section 6.
