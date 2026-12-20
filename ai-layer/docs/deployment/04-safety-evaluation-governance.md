# Deployment design, step 4: safety, evaluation and governance

Status: **approved by the owner, 2026-12-20**, with recommended decisions 1-4 (recorded in ADR 032 and
the 2026-12-20 amendment to ADR 014). Builds on steps 1 to 3 (approved; ADRs 029 to 031) and
on decisions already in place: abstain rather than guess (ADR 005), dev/test discipline (ADR 008 and
its amendment), clinician attestation (ADR 012), governance documents (ADR 014), and the freeze before
the test run (extraction plan, step 9). It states what can go wrong, what prevents or catches it, how
quality is measured before and during use, and who approves changes. It adds no new external facts;
the sources are in the ADRs it cites.

## 1. Safety principles (already decided, restated as the frame)

1. The system never makes a coverage or clinical decision and never sends anything to a payer on its
   own (ADR 009, amended).
2. Every finding cites its document, page and exact text, so a person can check the basis of each
   output instead of trusting it (Phase 3, built).
3. When evidence is missing, conflicting, unusable or fails validation, the answer is "unclear" or
   "missing" and goes to a person; it is never guessed (ADRs 005, 027, 028).
4. A clinician attests the final answers, and a person approves any package before it leaves (ADR 012,
   ADR 030).
5. A wrong "met" is the most harmful error, so the false-"met" rate is the primary safety metric
   (ADR 005).

## 2. Hazards and controls

| # | Hazard | Possible effect | Controls (prevent / catch) | How it is checked |
|---|---|---|---|---|
| H1 | A criterion shown "met" when the evidence does not support it | An incomplete request looks ready; denial or delay | Quote must be found on the page; the quote must state the value; Python check types decide, not the LLM; validation failures become "unclear"; clinician attestation | False-"met" rate on dev and test; audit sample of "met" findings in use |
| H2 | Evidence present but reported "missing" | Unnecessary requests to the clinician; extra work | Recall on "missing" measured; specialist can correct an answer (origin recorded as "edited") | Recall on "missing"; override rate per criterion |
| H3 | Wrong requirement answer at order entry (e.g. "not required" when it is) | Service scheduled without authorization; claim denial | Answers only from sourced, versioned pack rules with effective dates; "cannot determine" when payer or code is missing; tests per payer rule; the card shows its source | Lookup tests on the synthetic payer mix; monitoring of lookup answers against staff corrections |
| H4 | OCR misreads a value (seen on dev: "Type III" read as "Type LI") | A wrong value is extracted from a faxed page | Pages read by OCR are flagged with their OCR confidence; the case app shows the original page image beside each quote so the reviewer compares; low-confidence pages are highlighted *(decision 2)* | OCR error rates by page (Phase 2 results); share of errors on OCR pages in error analysis |
| H5 | Evidence from the wrong patient or order | A case shows another patient's evidence | The case app refuses to open unless the launch patient and order match the case; the worker reads only resources whose subject is the case's patient | Launch tests; read-scope tests |
| H6 | Policy text changes and the pack is out of date | Checks apply old criteria | Policy snapshots are hashed and dated; each pack has effective dates; a named owner reviews policy updates (step 6 assigns the role); a new policy means a new pack version | Snapshot hash tests; effective-date tests |
| H7 | A model or prompt change silently changes behaviour | Quality drops without anyone noticing | Change control (section 5): pinned model digest, versioned prompts, regression evaluation on the frozen dev set, governance approval | Regression results compared with the last approved run |
| H8 | Staff accept outputs without checking (automation bias) | H1 errors pass through | Quotes and sources shown with every finding; "unclear" shown prominently; attestation; shadow mode before staff see outputs (section 6) | Override and attestation-time patterns in monitoring |
| H9 | The system is down | Delays | Manual fallback; orders and the EHR queue are unaffected (ADR 030) | Downtime test (step 2, D2.9) |
| H10 | Patient data exposed | Privacy breach | Security controls in step 5; local inference only (ADR 001) | Step 5 |
| H11 | Performance differs across document sources or groups | Some patients' requests are handled worse | Results reported by document type and rendering (built); by Synthea age band and sex, labelled synthetic (ADR 014); real-population bias can only be assessed with local data at a site | Validation report; site validation |

## 3. Evaluation before use

**In this project (synthetic data):**
- Dev for tuning, test scored once after the freeze (ADR 008, amended): field-level precision, recall,
  F1, exact and normalized matches, evidence-quote correctness, correct "not found"; criterion-level
  false-"met" rate, recall on "missing", macro-F1, case accuracy; requirement-lookup accuracy on the
  payer mix; all with bootstrap 95% intervals.
- **Metric targets** *(decision 1)*: set in writing after the prompt-v2 dev results and before the
  freeze, so the targets cannot be bent to fit the test numbers. The test run reports pass or fail
  against them either way. Proposed form: an upper bound on the false-"met" rate (using the upper end of
  its 95% interval), a lower bound on recall on "missing", and a lower bound on evidence-quote
  correctness.
- Results go into the validation report (ADR 014), with every limitation stated: synthetic data, shared
  templates unless unseen formats are added, the three test cases viewed in Phase 1.

**At a real site (not possible in this project; written as the plan a site would follow):**
- Local validation on the site's own past requests, reviewed by its staff, before shadow mode, because
  the site's documents, payers and fax quality differ from the synthetic data.

## 4. Monitoring during use (the monitoring plan, ADR 014)

| Signal | How it is measured | Why |
|---|---|---|
| Audited false-"met" rate | Weekly review of a random sample of "met" findings by a UR nurse | The primary safety metric cannot be computed automatically in production |
| Override rate per criterion | Share of auto-filled answers edited by staff (origin "edited", already recorded) | Rising overrides point to a weak criterion or field |
| "Unclear" rate, "cannot determine" rate | Counts per criterion and per payer | Too many means low usefulness; too few may mean over-confidence |
| OCR share and confidence | Per case | Shifts in incoming document quality |
| Processing time, failed model calls | Per case (`model_call_failed` flag exists) | Operational health |
| Error reports | From the case app (section 7) | Direct signal from staff |
| Turnaround, touches per case, first-pass approval, denials | From case statuses and payer responses | Operational outcomes; measurable only with real payer responses |

Alert thresholds are set with the metric targets (decision 1) and reviewed by the governance committee.

## 5. Change control

- **What counts as a change:** the model or its digest, a prompt version, `fields.yaml`, `checks.yaml`,
  `pack.yaml`, normalization or grounding code, OCR settings, or a policy snapshot.
- **What each change needs:** a new version (files used in a scored run are never edited); a regression
  evaluation on the frozen dev set compared with the last approved run; the change and its results in
  the change log; governance approval before it reaches staff if any output can change.
- **Freeze manifest:** the SHA-256 hashes of everything that affects outputs (extraction plan step 9)
  are recorded per release; a run refuses to start if they do not match.
- **Emergency rollback:** the previous approved versions stay available and can be restored.

## 6. Shadow mode, then assisted mode

- **Shadow:** the system runs on real orders, but staff do not see its output; its results are compared
  with what staff did. Reason: it measures real-world quality without any effect on patients or staff.
- **Assisted:** staff see the outputs and remain responsible for every decision and submission.
- **Exit criteria from shadow to assisted** *(decision 3)*: a minimum number of cases per pack and payer,
  the audited false-"met" rate within its target, no unresolved safety-relevant error reports, and
  governance sign-off. The numbers are set with the metric targets.
- **In this project:** the test-set evaluation plays the role of shadow mode (outputs compared with the
  answer key standing in for staff decisions); a real shadow phase needs a site.

## 7. Error reporting

- **Decision** *(decision 4)*: the case app has a "report a problem" action on every finding (wrong
  value, wrong quote, wrong page, wrong requirement answer, other), saved with the case, criterion,
  version and the reporter's role, and visible in monitoring.
- **Reason:** staff see errors first; a report tied to the exact finding and version is what makes
  triage and the change log possible. The Joint Commission/CHAI guidance cited in ADR 014 includes
  voluntary reporting of AI safety events.
- **Triage:** reports are reviewed weekly with the audit sample; a confirmed error becomes a test case on
  the dev side (never added to the test set).

## 8. Governance documents and approvals

- **Documents** (`docs/governance/`, ADR 014): model card, validation report, monitoring plan, plus the
  intended-use statement (step 1) and the change log (section 5).
- **Approvals:** the governance committee approves the documents before shadow mode, the move to
  assisted mode, and any change that can alter outputs.
- **In this project:** the documents are written and kept current each milestone; the committee is a
  role described for a site, not a body that exists here.

## 9. Owner decisions for this step

| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | Metric targets | Set after the prompt-v2 dev results, before the freeze; false-"met" upper bound, recall-on-"missing" and evidence-quote lower bounds | Targets fixed before the test run cannot be bent to fit it |
| 2 | OCR pages in the case app | Flag OCR pages with their confidence and show the original page image beside each quote | Catches OCR misreads (seen on dev) by letting the reviewer compare |
| 3 | Shadow-to-assisted exit criteria | Minimum cases per pack and payer, audited false-"met" within target, no open safety reports, governance sign-off | Moves staff onto the tool only after real-world evidence |
| 4 | Error reporting | "Report a problem" on every finding, feeding monitoring and triage | Ties each report to the exact finding and version |

## 10. What changes if this is approved

- A new ADR records sections 2 and 5 to 7 (hazard controls, change control, shadow/assisted, error
  reporting); ADR 014 is amended to add the intended-use statement and the change log to the governance
  documents.
- The extraction plan gains, before step 9, "set and record metric targets" (decision 1).
- The case app (Stage B item 5) includes the page image beside each quote and the "report a problem"
  action; the dashboard (item 8) shows the monitoring signals.
- CLAUDE.md: the open "set metric targets" task gets its timing.
