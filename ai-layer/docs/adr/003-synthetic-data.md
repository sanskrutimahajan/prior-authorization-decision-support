# ADR 003: Synthetic patients and planted evidence as the answer key

**Context.** Scoring needs ground truth per criterion, including *where* the evidence is. Real records
are unavailable and would bring privacy obligations.

**Options considered.** (a) Public clinical note datasets (e.g. MIMIC): credentialed access, no
prior-auth labels. (b) LLM-written notes labelled afterwards: labels are opinions. (c) Synthea patients
plus generated documents where evidence is planted, absent or ambiguous by design.

**Decision.** (c). Synthea provides demographics and conditions as FHIR R4; a seeded case generator
writes the sleep report, office note, problem list and order, recording each planted span (document ID,
character offsets) in the answer key. Generator version and seed are stored per case.

**Consequences.** Every verdict and every citation can be scored. The language is not real clinical
language, so results say nothing about clinical accuracy (see "Do not claim"). Label errors are possible
and tracked as their own error category after hand spot-checks.
