# ADR 002: Criteria come only from Medicare NCD/LCD text, cited by section

**Context.** Every verdict must trace to a policy sentence. Secondary summaries (CMS overview pages,
vendor guides) paraphrase and can be wrong; commercial payer policies are often not public.

**Options considered.** (a) Invented demo rules (as in the Power Apps app). (b) Commercial payer PDFs.
(c) Medicare NCD/LCD text.

**Decision.** Criteria come only from NCD and LCD text, saved as hashed snapshots in each pack's `policies/` folder (ADR 017).
Each criterion cites document and section and stores the exact sentence; a contract test checks that the
sentence exists in the snapshot. Where a summary disagrees with the NCD/LCD text, the NCD/LCD wins.

**Consequences.** Medicare rules only, not commercial payers. Criteria that depend on a document we could
not snapshot (LCD L33718 for CPAP-01) are marked `pending_confirmation` until the text is saved.
