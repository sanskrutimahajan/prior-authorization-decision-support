# ADR 012: Draft QuestionnaireResponse, answer origin and attestation

**Context.** DTR's output is a FHIR [QuestionnaireResponse](https://hl7.org/fhir/R4/questionnaireresponse.html)
written back to the EHR, and the user can fill missing information by hand
([DTR use cases](https://hl7.org/fhir/us/davinci-dtr/en/usecases.html)). DTR records where each answer came from with the
[information-origin extension](https://hl7.org/fhir/us/davinci-dtr/en/StructureDefinition-information-origin.html)
(source: auto-client, auto-server, override, manual), and requires it when a user edits an answer
([DTR spec](https://hl7.org/fhir/us/davinci-dtr/en/specification.html#separating-user-provided-information-from-cql-retrieved-information)).
DTR notes that a human will likely need to review information before it is shared
([DTR privacy, safety and security](https://hl7.org/fhir/us/davinci-dtr/en/security.html)); it does not define an attestation step.

**Options considered.** (a) Plain JSON verdicts only. (b) Draft QuestionnaireResponse with origin tags,
final after review. (c) As (b), plus a named attestation step.

**Decision.** (c). The checklist is also encoded as a CPAP FHIR Questionnaire (one item per criterion).
The system writes a draft QuestionnaireResponse plus a gap list. Each answer carries its origin:
auto-filled (encoded as information-origin `auto-client`), edited (`override`) or manual (`manual`).
The attestation step is this project's design choice, not a DTR requirement: a case becomes final only when
a user with the clinician role attests, and the attestation records user, time and the hash of what was
attested. Reviewer overrides keep their reason and feed error analysis.

**Consequences.** More UI and state (Phase 3). Evidence quotes and policy references still travel with
each answer, so the reviewer sees why it was filled.
