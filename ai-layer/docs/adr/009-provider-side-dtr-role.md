# ADR 009: Provider-side documentation-readiness tool in the DTR role

**Context.** The target users are staff inside a provider organization who prepare prior-auth requests
(prior-auth specialists, ordering clinicians), not payers. HL7 Da Vinci splits the workflow into three
guides: [CRD](https://hl7.org/fhir/us/davinci-crd/) (is prior auth or documentation needed?),
[DTR](https://hl7.org/fhir/us/davinci-dtr/) (gather the documentation) and
[PAS](https://hl7.org/fhir/us/davinci-pas/) (submit the request). The
[CMS-0057-F fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f)
lists CRD STU 2.0.1, DTR STU 2.0.0 and PAS STU 2.0.1 as recommended (not required) implementation guides.
For payers, a [CMS FAQ to Medicare Advantage organizations (HPMS memo, 2024-02-06)](https://www.cms.gov/files/document/hpms-memo-faq-coverage-criteria-and-utilization-management-020604pdf.pdf)
says an algorithm or AI tool may assist, but coverage decisions must rest on the individual patient's
circumstances.

**Options considered.** (a) Payer-side tool that recommends approve/deny. (b) Provider-side tool that only
reports documentation readiness. (c) Both sides.

**Decision.** (b). The system plays the DTR role on the provider side: it checks the chart against the
written criteria, drafts answers with evidence, and lists gaps. It makes no coverage determinations, gives
no clinical advice, and never submits anything. Its intended use is administrative documentation support;
software for administrative support of a health care facility is excluded from the device definition in
[FD&C Act §520(o)(1)(A)](https://www.govinfo.gov/content/pkg/USCODE-2023-title21/html/USCODE-2023-title21-chap9-subchapV-partA-sec360j.htm).
Whether a particular deployment fits that exclusion is a regulatory judgment this project does not make.

**Consequences.** The payer review side is not modelled. Case results say "documentation complete /
incomplete", never approve/deny. CRD (CDS Hooks), PAS submission and X12 278 are out of scope.
Open: which DTR version to target (CMS recommends STU 2.0.0; the current publication is 2.2.0).

## Amendment (2026-12-20, deployment design step 1; see ADR 029)

**What changed.** The owner chose to model how a hospital runs prior authorization end to end on the
provider side. Two things come into scope that the consequences above excluded:
- **A requirement check at order entry** (CDS Hooks) answering whether prior authorization,
  documentation only, or nothing is required, from the hospital's own versioned policy packs. This is
  not a payer's CRD service.
- **A draft submission package** assembled for a person to review and approve.

**Unchanged.** The system makes no coverage or clinical decisions, sends nothing to a payer on its own
(no automatic X12 278 or PAS submission), and does not model payer review. Its intended use remains
administrative support, stated in [`docs/deployment/01-intended-use.md`](../deployment/01-intended-use.md).
