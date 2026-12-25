# ADR 036: Approximate quote grounding on OCR-read pages

**Status:** Accepted (owner, 2026-12-20; plan owner decision before step 4).

**Context.** Every extracted value needs a quote that is located in the ingested page text
(`priorauth.grounding.locate`: exact substring, else a whitespace-insensitive match). On scanned pages
the page text comes from OCR, and the model often copies a line with the OCR misreads corrected, so its
quote is no longer in the page text. On dev with prompt v1, 26 of the 30 values rejected as
`ungrounded` were on scanned pages
([phase4-v1-dev.md](../../evals/notes/medicare-dme-mac-cpap-v1.2/phase4-v1-dev.md)).

**Options considered.** (a) Keep exact grounding everywhere: strict, but loses values on faxes, which
are common in prior-auth packets. (b) Approximate grounding on every page: text-layer pages have no
OCR noise, so a non-exact quote there is a model error and should stay rejected. (c) Approximate
grounding on OCR-read pages only, with safeguards.

**Decision.** (c).
- Exact grounding is tried first on every page (stated page, then the others). Only if it fails, an
  approximate match is tried on pages whose ingestion method is `ocr`.
- A match is accepted when the edit distance between the whitespace-collapsed quote and a substring of
  the whitespace-collapsed page text is at most `floor(rate x quote length)`, with `rate` from
  `extraction.ocr_quote_max_error_rate` (0.10, the same 10% character error rate the field evaluator
  uses for "evidence quote correct"). Short quotes therefore get no tolerance (a 9-character quote
  must match exactly).
- The best match must be unique on the page: if two non-overlapping places tie for the smallest
  distance, the quote is rejected with the flag `approximate_quote_ambiguous`.
- The evidence stored is the page's own text at the matched offsets, never the model's corrected copy,
  and the value must still pass the value-in-quote check against that page text.
- The evidence carries the flag `approximate_quote`, so a reviewer knows to compare it with the page
  image, which the case app shows beside OCR quotes (ADR 032).
- The search is a general engine function (`priorauth.grounding.approx`); the evaluation harness
  (`priorauth_evals.textmatch`) reuses it instead of keeping its own copy.

**Consequences.**
- Grounding is no longer "the model's quote is on the page character for character" on OCR pages; it
  is "a place on the page within 10% edits of the model's quote, unique on that page". Reports state
  how many values were grounded approximately.
- Setting the rate to 0 turns the feature off; results files record the rate used.
- A different rate is a change under ADR 032 change control (re-run the frozen dev set).
