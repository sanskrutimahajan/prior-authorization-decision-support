# ADR 020: Facet joint interventions as the second pack, replacing home oxygen

**Context.** Home oxygen was the planned second service. Like CPAP it is durable medical equipment, so it
would test the engine on a similar kind of request. A procedure performed and submitted by a hospital
outpatient department needs different evidence (procedure history, imaging, prior treatment, pain
documentation) and different FHIR resource types, which is a stronger test of ADR 017. CMS runs a
[nationwide prior authorization process for certain hospital outpatient department (OPD) services](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services)
and added facet joint interventions for services on or after July 1, 2023. The same page notes that on
2024-08-05 CMS removed two add-on codes (CPT 64492 and 64495) from the list.

**Options considered.** (a) Home oxygen (equipment, like CPAP). (b) Facet joint interventions (hospital
outpatient procedure).

**Decision.** (b). The pack uses the LCD of the A/B MAC covering Massachusetts. Massachusetts is in
[A/B MAC Jurisdiction K](https://www.cms.gov/Medicare/Medicare-Contracting/Medicare-Administrative-Contractors/Who-are-the-MACs-A-B-MAC-Jurisdiction-K-JK)
(National Government Services on the CMS MAC page). The candidate LCD is
[L35936, Facet Joint Interventions for Pain Management](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdId=35936);
the Medicare Coverage Database lists its JK contractor as Wellpoint Federal since 2026-04-01, which the
CMS MAC page does not yet reflect.

**Consequences.** One more policy to trace with the same review as CPAP (every criterion mapped to an exact
LCD sentence, every sentence covered or excluded). No facet joint criteria are written until that
tracing is done; none are invented. Open before tracing: confirm L35936 is the LCD to use for JK and record
the contractor naming; snapshot and hash its text. Whatever the facet pack needs that the engine lacks is
logged as an engine change (ADR 017).
