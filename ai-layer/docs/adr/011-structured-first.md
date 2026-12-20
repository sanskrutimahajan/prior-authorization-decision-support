# ADR 011: Structured data first, LLM only for narrative text

**Context.** In DTR, the questionnaire is pre-populated by running CQL against the EHR's FHIR server
([DTR background, "Underlying Technologies"](https://hl7.org/fhir/us/davinci-dtr/en/background.html);
[DTR pre-population](https://hl7.org/fhir/us/davinci-dtr/en/specification.html#pre-population)). DTR also requires that, for HIPAA
minimum necessary, the queries limit requests to items relevant to the documentation requirements
([DTR privacy, safety and security](https://hl7.org/fhir/us/davinci-dtr/en/security.html)). Some CPAP evidence is coded (age, OSA diagnosis
code, hypertension, dates); some exists only in narrative text (scoring rule, symptoms, test setting).

**Options considered.** (a) Send every criterion and the whole chart to the LLM. (b) Deterministic
queries only. (c) Deterministic queries first, LLM only for what remains.

**Decision.** (c). Path A answers criteria from coded FHIR data with deterministic Python queries
(CQL-style; real CQL is not required for v1). Path B sends only the remaining criteria, and only the
relevant narrative documents, to the LLM, which extracts facts that Python turns into verdicts (ADR 004).
Each criterion declares its extraction path, the resource types it needs and its look-back window; nothing
else is loaded. Every verdict records which path produced it.

**Consequences.** Fewer LLM calls and more deterministic verdicts. Two extraction paths to build and test,
and an extra baseline: (c) structured path only. When coded and narrative data disagree, the criterion
becomes "unclear" (ADR 005).
