# ADR 028: Check declarations in the pack, and how field status becomes a verdict

**Status:** Accepted (owner, 2026-12-20; plan decisions 3, 4 and 5).

**Context.** Criteria must be evaluated by reusable check types, not per-criterion code (generality
rule 3), and adding a pack must need no engine change (rule 4). Each criterion therefore has to
declare which check type applies and with what parameters. Pack v1.2's `checklist.json` and
`extraction/fields.yaml` have already been read by scored evaluations, so changing them would make
saved results irreproducible. Separately, extraction gives each field one of several outcomes, and the
checks need a fixed rule for turning those into `met`, `missing` or `unclear`.

**Options considered (where declarations live).** (a) Edit `checklist.json` in place. (b) A new pack
version v1.3; clean, but the pack folder holds the dataset, which would be copied (about 11 MB).
(c) A new file `checks.yaml` in pack v1.2, which changes no existing file.

**Decision.**
1. **Declarations:** (c). Pack v1.2 gets `checks.yaml`, binding each criterion to check types and
   their parameters, read alongside the checklist. Parameters already in the checklist (for example
   thresholds and allowed categories) are referenced, not copied.
2. **Field outcome to check input:** found → the check type decides; not found → `missing`;
   conflicting values → `unclear`; mentioned without a usable value (ADR 027) → `unclear`; a model
   answer rejected by validation (quote not on the page, value not in the quote, unparseable, out of
   range, model call failed, invalid output) → `unclear`. This applies ADR 005 (a criterion becomes
   unclear when output fails validation, on timeout, or when a quote fails the grounding check).
3. **Rule edges with no policy answer yet:**
   - An evaluation dated the same day as the sleep test → `unclear`. The "before the sleep test"
     requirement comes from LCD L33718, which is still pending confirmation (checklist note on
     CPAP-01), so the system abstains and the reviewer decides.
   - An AHI or RDI strictly between 14 and 15 → `unclear`. NCD 240.4 B.5 as written covers neither
     range (checklist note on CPAP-05).

**Consequences.**
- A check reads only declared fields, so the checks can be tested by feeding the answer key's gold
  field values and comparing with its criterion labels; that separates rule errors from extraction
  errors.
- Both rule edges are revisited when the LCD text is traced; a change gets a new `checks.yaml` version.
- `rules/` keeps 100% branch coverage, and the service-term check covers the new engine code.
