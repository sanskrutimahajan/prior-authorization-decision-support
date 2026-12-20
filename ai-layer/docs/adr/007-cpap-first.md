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
