# ADR 007: CPAP as the first service

**Context.** The first service should have criteria that are explicit, checkable and well documented, and
a real documentation problem to point at. CMS's
[Provider Compliance Tips for CPAP devices and accessories](https://www.cms.gov/training-education/medicare-learning-networkr-mln/compliance/medicare-provider-compliance-tips/cpap-devices-accessories)
report that insufficient documentation accounted for 71.2% of improper payments for positive airway
pressure devices in the 2024 reporting period.

**Options considered.** Lumbar imaging (the existing app's demo, but invented rules), home oxygen,
CPAP for OSA.

**Decision.** CPAP for OSA, initial coverage only:
[NCD 240.4](https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=226&ncdver=3) section B
(snapshot in `packs/medicare/dme-mac/cpap/v1.1/policies/`) and LCD L33718 (snapshot pending). The NCD criteria are numeric
(AHI/RDI thresholds, the 2-hour event minimum, 4% desaturation for hypopneas). The date-based criterion
(evaluation before the sleep test, CPAP-01) depends on LCD L33718 and is pending confirmation.
Home oxygen was the planned second service; facet joint interventions replaced it (ADR 020).

**Consequences.** Narrow scope until service 2. Continued coverage after 12 weeks, patient education and
CED are excluded and listed in the checklist's `exclusions`.

## Amendment (2026-12-20, deployment design step 1)

**What changed.** Original Medicare does not require prior authorization for CPAP: HCPCS E0601 is not on
the [DMEPOS Required Prior Authorization List](https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/dmepos/downloads/dmepos_pa_required-prior-authorization-list.pdf)
(updated 2026-07-29, 82 codes; checked 2026-12-20). Medicare Advantage plans must follow Traditional
Medicare's national and local coverage determinations when deciding medical necessity, using internal
criteria only where those are not fully established
([CMS-4201-F fact sheet](https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f)).

**Amended framing.** For Original Medicare the CPAP pack checks documentation against the coverage
criteria (no prior authorization step); for a Medicare Advantage plan that requires prior authorization
it checks the same NCD/LCD criteria before the request. The v1 pilot uses both, with the Medicare
Advantage plan synthetic (no real plan is named). The pack's criteria do not change.
