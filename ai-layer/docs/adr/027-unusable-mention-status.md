# ADR 027: A field status for "mentioned without a usable value"

**Status:** Accepted (owner, 2026-12-20; plan decision 1).

**Context.** Extraction reports each field as found (with a grounded quote) or not found. Five
profiles in the dataset are labelled `unclear`, not `missing`, because the document refers to the
evidence but gives no usable value: an undated visit (`p01_undated`), an order with a missing signature
(`p02_ambiguous`), recording time given as "see technician log" (`p06_ambiguous`), a scoring rule with
no values (`p07_vague`), and an impression with no stated diagnosis (`p00_no_dx`). With two statuses the
system can only call these `missing`, which contradicts the labels and hides what a reviewer needs to
know ("the order is unsigned" calls for a different request than "there is no order").

**Options considered.** (a) Keep two statuses and report the mismatch. (b) Infer `unclear` whenever a
document of the expected type exists but the field is not found; this fails on the data, because a
visit for another problem and a report without a scoring rule are labelled `missing`. (c) Add a third
status that the extractor reports, with the quote of the unusable mention.

**Decision.** (c). Extraction output gains a status for a field the document mentions without a usable
value. It needs a quote that is grounded on the page like any other evidence; it carries no value. It
becomes `unclear` in the checks (ADR 028).

**Consequences.**
- The engine's extraction output schema, the validator and the prompt change; the prompt becomes a new
  version, since used prompt files are never edited.
- The case generator records the five kinds of unusable mention as field gold, so the answer keys get a
  new dataset version (`cpap-ds-v3.1`). The PDFs and the dev/test split stay byte-identical; a contract
  test checks the hashes.
- The field evaluator scores the new status separately, so it cannot inflate or hide value accuracy.
