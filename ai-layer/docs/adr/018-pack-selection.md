# ADR 018: Pack selection by payer, jurisdiction or plan, service code and date of service

**Context.** Coverage rules differ by payer and change over time. In Medicare fee-for-service, a Local
Coverage Determination is made by a Medicare Administrative Contractor (MAC) and covers that MAC's
jurisdiction ([CMS: LCD process](https://www.cms.gov/cms-guide-medical-technology-companies-and-other-interested-parties/coverage/local-coverage-determination-process-and-timeline)),
so the same service can have different documentation requirements in different jurisdictions. Commercial
payers differ by plan. Policies have effective dates and revisions.

**Options considered.** (a) One pack per service, ignoring payer and jurisdiction. (b) Select by service
code only. (c) Select by payer + jurisdiction or plan + service code + date of service.

**Decision.** (c). Each pack declares its payer, its jurisdiction or plan, the service codes it applies to,
and its effective date range. The engine selects the pack whose metadata matches the request. Exactly one
pack may match; zero or several matches fail loudly with an error naming the request key, never a silent
fallback. The selected pack's ID and version are recorded on the case and in every run.

**Consequences.** More metadata per pack. Overlapping effective dates between pack versions are a pack
authoring error that the zero/several-match check surfaces. Service codes used in pack metadata need a
primary source, like any other external fact.
