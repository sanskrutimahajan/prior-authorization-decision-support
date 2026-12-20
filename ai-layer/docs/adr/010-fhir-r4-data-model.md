# ADR 010: FHIR R4 / US Core data model

**Context.** Real EHRs exchange data as FHIR R4, and the Da Vinci guides (ADR 009) are written against
FHIR R4 and [US Core](https://hl7.org/fhir/us/core/). Synthea, used for synthetic patients (ADR 003),
[exports FHIR R4](https://github.com/synthetichealth/synthea/wiki/HL7-FHIR). Today the case generator
reduces the Synthea bundles to a roster and writes plain-text documents; no FHIR resources are emitted.

**Options considered.** (a) Keep plain text and JSON. (b) FHIR R4 resources in and out.

**Decision.** (b). Inputs are FHIR R4 resources: Patient, Condition, Observation,
[DocumentReference](https://hl7.org/fhir/R4/documentreference.html) (office notes, sleep reports),
ServiceRequest (the sleep test and CPAP orders) and Coverage. Generated narrative documents are stored as
DocumentReference attachments; coded facts (diagnoses, comorbidities, dates) also appear as Condition and
Observation resources so the structured path (ADR 011) has data to read. Resources are validated against
FHIR R4 before use.

**Consequences.** Extra mapping work for the generator, and a new dataset version (the frozen split keeps
its case IDs). Coded and narrative data must agree, which the answer key has to reflect.
Open: which US Core version to profile against (current publication is 9.0.0; DTR 2.2.0 references
US Core 3.1.1, 6.1.0 and 7.0.0).
