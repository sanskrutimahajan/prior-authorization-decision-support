# ADR 031: Data contracts with the EHR, code sources and synthetic data loading

**Status:** Accepted (owner, 2026-12-20; deployment design step 3,
[`docs/deployment/03-data-contracts.md`](../deployment/03-data-contracts.md), which holds the field-level
tables and the reasoning).

**Context.** Steps 1 and 2 (ADRs 029, 030) put the system inside the hospital's EHR workflow. Before any
integration code is written, the data it reads and writes, the code systems it uses and the source of
every code must be fixed, along with how the synthetic data is placed in the simulated EHR.

**Decision.**
1. **Versions:** FHIR R4 (4.0.1) and US Core 6.1.0. Under ONC's HTI-1 rule, USCDI v3 is the only USCDI
   version for certified health IT from 2026-01-01 and US Core 6.1.0 is the guide adopted for it
   ([ONC HTI-1](https://healthit.gov/regulations/hti-rules/hti-1-final-rule/)). This answers the open US
   Core question. The DTR version stays open until the Questionnaire work.
2. **Reads (minimum necessary):** Patient, Coverage (US Core Coverage, with the payer Organization),
   ServiceRequest, DocumentReference and Practitioner for this patient and order only, and documents
   only of each criterion's declared types and look-back window. The date of service is
   ServiceRequest.occurrence, else authoredOn. A missing payer or service code makes the lookup answer
   "cannot determine"; it never guesses.
3. **Writes:** one Task per order (updated by re-checks) and one summary DocumentReference linked to the
   order; QuestionnaireResponse later.
4. **Code sources:** HCPCS E0601 from the CMS Master List and the coding table of LCD L33718 (this closes
   the long-open "E0601 is unsourced" item); LOINC codes looked up on loinc.org, never recalled (28633-6
   for the polysomnography report); CPT for the facet joint pack as codes only, with no descriptions and
   with the AMA copyright notice, because CPT descriptions need an AMA agreement outside CMS programs
   ([CMS copyright notices](https://www.cms.gov/files/document/copyright-guidelines-cpt-cdt-nubc-code-sets-all-years.pdf));
   project-defined codes in a project code system, never presented as a standard.
5. **Pack metadata:** each pack gets a `pack.yaml` with its service codes and their sources, effective
   dates, and per-payer requirement answers (prior authorization / documentation only / not required)
   with sources and, where they apply, decision timeframes.
6. **Synthetic data in the EHR:** one FHIR transaction bundle per case, loaded into HAPI FHIR with
   conditional creates (reloading never duplicates); each case gets one Coverage, Original Medicare or
   the synthetic Medicare Advantage plan, 50/50 by seed and balanced in dev and test (criterion labels
   unchanged; dataset version `cpap-ds-v3.2`); answer keys are never loaded; every bundle is validated
   against US Core 6.1.0 with the HL7 FHIR Validator before loading (offline step if slow).

**Consequences.**
- Items still **to verify** before their part is built: the value set Coverage.type binds to and its
  codes; the LOINC code for a home sleep apnea test report and for the other document types; the
  ICD-10-CM source citation; the FHIR Validator's download, licence and run time; the summary
  document's type code and author (author in deployment step 5).
- Stage B item 1 builds `pack.yaml`; item 2 builds the loader and validation.
