# ADR 017: Policy packs; the engine has no service-specific code

**Context.** The project started as a CPAP checker. The goal is now a general prior-auth
documentation-readiness engine for medical-benefit services across payers. If CPAP knowledge (criteria,
thresholds, prompts, document types) sits in engine code, every new service means engine changes and the
claim of generality cannot be tested.

**Options considered.** (a) One code path per service. (b) A general engine with service and payer content
in versioned data folders ("policy packs"). (c) A general engine with content in a database edited at runtime.

**Decision.** (b). All service- and payer-specific content lives in a versioned folder
`packs/<payer>/<jurisdiction>/<service>/<version>/` containing: the FHIR Questionnaire; criteria
definitions (check type, parameters, extraction path, FHIR resource types, look-back window, policy
reference, exact source sentence); fact-extraction JSON schemas and prompts; hashed policy snapshots;
effective dates and the service codes the pack applies to; case-generator configuration, test cases and
answer key. The engine reads packs and contains no service-specific logic. A CI check fails if
service-specific terms (for example "CPAP", "AHI", "facet") appear in engine code outside `packs/`.
Adding a pack must need zero engine changes; any change that turns out to be needed is logged and moved
into the general layer. Evals are reported per pack and combined.

**Consequences.** Upfront abstraction work: the existing CPAP checklist, dataset, generator settings and
baseline rules move into a pack (Phase 2). Packs are versioned like code, so every run records the pack
version it used. Content in files, not a database, keeps packs reviewable and diffable.
