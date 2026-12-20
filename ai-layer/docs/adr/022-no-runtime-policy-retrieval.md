# ADR 022: No runtime policy retrieval; the checklist is selected by lookup

**Context.** An earlier plan retrieved policy text per request and measured recall@k for the correct
policy section. In DTR, the payer supplies the Questionnaire for a service; the provider side retrieves it
through the [`$questionnaire-package` operation](https://hl7.org/fhir/us/davinci-dtr/en/specification.html#retrieving-questionnaire-packages)
rather than searching policy text.

**Options considered.** (a) Retrieve policy sections at runtime for each criterion. (b) Select a versioned
pack by lookup (ADR 018) and attach the policy text to each criterion as its citation.

**Decision.** (b). Retrieval stays only for narrative patient documents (finding evidence passages), not for
policy text.

**Consequences.** The policy-retrieval eval is dropped. Retrieval is evaluated as evidence retrieval:
recall@k against the planted evidence offsets in the answer key. The spec's metric table still lists
"Recall@k for the correct policy section"; under this ADR that metric is replaced by evidence recall@k.
