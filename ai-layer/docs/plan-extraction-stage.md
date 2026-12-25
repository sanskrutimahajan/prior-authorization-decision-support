# Plan: finishing the extraction stage, then the rest of the spec

Status: **approved by the owner on 2026-12-20**, with all eight recommended decisions (table at the
end). Nothing in this plan is built yet unless it says so.
Each step lists a **decision**, the **reason**, the **alternatives** rejected, the **checks** that
show it is done, and what it **depends on**. Decisions marked *(open)* need the owner's answer;
the recommendation is stated with its reason. Decisions that change the design are recorded as
ADR 027 (decision 1), ADR 028 (decisions 3, 4, 5) and the ADR 008 amendment (decision 8).

Where things stand (verified in the repo on 2026-12-20): the engine runs from a PDF to extracted,
grounded, normalized fields; the evaluation harness and both datasets are built; 180 tests pass.
Criterion verdicts from extracted fields, the gap list, FHIR, the API, storage and the UI are not
built. Work is on branch `ai-layer-extraction-stage` (PR #1, open, not merged).

Timing basis: 28.3 seconds per model call (measured in the smoke run), dev averages 4.51 documents
per case (433 documents), so a full dev or test run is about 3.4 hours and 24 cases about 51
minutes, on mains power.

---

## Stage A: finish the extraction-stage request

### Step 1: finish the dev run with prompt `extract-v1`

- **Decision:** resume the stopped run (31 of 96 cases done) on mains power, unchanged.
- **Reason:** v1 is the "before" measurement every later change is compared with. The finished cases
  replay from the response cache, so only about 65 cases (about 2.4 hours) need the model.
- **Alternatives:** restart from scratch (wastes 31 cached cases); skip v1 and go straight to v2
  (no baseline to show the effect of tuning).
- **Checks:** 96 case files written; documents flagged `model_call_failed` counted and listed (target
  zero); seconds per call back near 28.
- **Depends on:** the laptop on mains power (it stopped at 4% battery).

### Step 2: score v1 and analyse the errors

- **Decision:** score with `priorauth_evals.field_eval` against the answer key and next to the regex
  baseline, and write the error analysis from its error categories with examples.
- **Reason:** the evaluator's definitions are fixed in its docstring and copied into every results
  file, so v1, v2 and the baseline are scored identically; categories come from the extraction flags,
  so each error has a recorded cause rather than a guess.
- **Alternatives:** hand inspection only (not reproducible); a separate metric per field type (harder
  to compare).
- **Checks:** results file written to `evals/results/medicare-dme-mac-cpap-v1.2/`; every number in
  the notes appears in that file.
- **Depends on:** step 1.

### Step 3: add a "mentioned without a usable value" field status *(decision 1, approved; ADR 027)*

**Done 2026-12-20.** Answer keys `cpap-ds-v3.1` (gen-2.1: 46 unusable mentions, 42 case-level
`unusable` answers; PDFs and split unchanged); engine output schema version 2 (`status: found |
mentioned_without_value | not_found`, setting `extraction.output_schema_version`, default 1 so v1 runs
replay); `unusable` in `ExtractedValue`/`FieldResult`, validator and merge; evaluator scores unusable
detection on its own. v1 and regex re-scored on v3.1: value scores unchanged; neither detects the new
status (v1 schema cannot express it). Notes:
`evals/notes/medicare-dme-mac-cpap-v1.2/step3-unusable-status.md`. The prompt that describes the new
status is `extract-v2` (step 4), run with output schema version 2.

**Owner decision before step 4 (2026-12-20): approximate quote grounding on OCR pages, allowed**
(ADR 036). Exact first; then OCR-read pages only, within 10% edits, unique best match, page text
stored and flagged. v1 replay on dev: 21 values recovered, all correct; step 4 compares against these
numbers (`evals/notes/medicare-dme-mac-cpap-v1.2/ocr-approximate-grounding-dev.md`).

- **Decision (recommended):** extend extraction output with a third status for a field the document
  refers to but gives no usable value for, reported with its quote. Record it in the answer key for
  the five profiles where this happens and score it separately.
- **Reason:** five dev profiles are labelled `unclear`, not `missing`, because the document mentions
  the evidence without a usable value: an undated visit (`p01_undated`), a missing order signature
  (`p02_ambiguous`), recording time "see technician log" (`p06_ambiguous`), a scoring rule with no
  values (`p07_vague`), and no stated diagnosis (`p00_no_dx`). With only found / not found, the system
  can only call these `missing`, which contradicts the labels and loses the information a reviewer
  needs ("the order exists but is unsigned" asks for a different action than "there is no order").
  The two other ambiguous profiles are already handled: conflicting AHI values (`conflicting`) and an
  unspecified test type (its own category value).
- **Consequences:** engine output schema and prompt change (so the prompt becomes a new version, not
  an edit); gen-2.0 records the five kinds of unusable mention as field gold, so the answer keys get a
  new dataset version (`cpap-ds-v3.1`); the PDFs and split stay byte-identical (checked by hash).
- **Alternatives:** accept that these become `missing` and report the mismatch (simple, but the
  output would be wrong for real reviewers); infer `unclear` whenever a document of the expected type
  exists but the field is not found (fails: a visit for another problem and a report without a
  scoring rule are `missing` in the labels, not `unclear`).
- **Checks:** schema and validator tests; answer-key contract tests (gold quotes on their pages);
  PDF hash unchanged; dev scores for the new status reported on their own.
- **Depends on:** step 2 (so v1 is scored first), owner decision 1.

### Step 4: tune the prompt on dev (`extract-v2`)

- **Decision:** write `extract-v2.md` (v1 stays untouched), iterate on a fixed tuning subset of 23
  dev cases, one per profile (the first case of each profile by case ID), for at most four rounds
  *(decision 7, approved)*, then run v2 once on the full dev split.
- **Reason:** a one-per-profile subset covers every failure type the data contains, including the
  rare hard cases, at about 50 minutes per round; capping the rounds limits overfitting to the subset
  and the time spent; the full dev run then shows whether gains hold on the 73 cases not tuned on.
  Prompt files are never edited after a scored run (CLAUDE.md invariant), so each version is a file.
- **Alternatives:** every fourth dev case (deterministic but can miss rare profiles); tuning on the
  full dev split each round (about 3.4 hours per round); unlimited rounds (overfits, no stopping rule).
- **Checks:** each round's subset scores saved; recall rises without precision falling; the full dev
  run on v2 confirms the change on the other 73 cases.
- **Depends on:** steps 2 and 3.

### Step 5: decide whether to add unseen document formats

- **Decision:** apply the agreed rule: add the set only if the regex baseline's dev F1 is above the
  LLM's or inside the LLM's 95% interval.
- **Reason:** owner instruction "if needed then only add". When the two are indistinguishable on
  templates the baseline's author also wrote, only formats nobody tuned on can show whether the LLM
  adds anything; when the LLM is clearly ahead, the extra set costs about 3.4 hours of model time
  plus template work for no new information.
- **If added:** freeze extraction first (step 9's manifest), then write new templates for the 96
  test cases only, with contract tests and a spot-check sheet.
- **Alternatives:** always add it (cost without need); never add it (comparison may be
  uninformative).
- **Checks:** the rule's inputs quoted from the results files; if added, contract tests pass.
- **Depends on:** step 4.

### Step 6: reusable check types

- **Decision:** add generic check types in `rules/`: number against a threshold or range, date
  order, category in a set, condition documented with a required assertion, and a person named (for
  "ordered by" and "supervised by"), next to the existing AND/OR logic. Each criterion declares its
  check type and parameters in the pack.
- **Reason:** generality rule 3 (rules are reusable check types, not per-criterion code) and rule 4
  (the facet joint pack must need zero engine changes); the parameters already exist in the
  checklist (`min_index`, `qualifying_types`, `symptoms`, ...). `rules/` keeps 100% branch coverage.
- **Where the declarations live** *(decision 5, approved; ADR 028)*: recommended, a new file `checks.yaml` in pack
  v1.2. Reason: it changes no existing file, so every saved result stays reproducible, and it avoids
  copying the 11 MB dataset into a new pack folder. Alternative: a new pack v1.3 (cleanest "versions
  never change", but duplicates the dataset); editing `checklist.json` in place (changes a file a
  scored evaluation already read).
- **How field status becomes verdict input:** found → the check decides; not found → `missing`;
  conflicting → `unclear`; mentioned without a usable value → `unclear`; a model answer rejected by
  validation (quote not on the page, value not in the quote, unparseable, model call failed) →
  `unclear`. Reason: CLAUDE.md invariant "quote not found → unclear" and ADR 005 (abstain over
  guess): a rejected answer means something may be there, so a person should look.
- **Open rule edges:** a visit on the same day as the test *(decision 3, approved; ADR 028)*, recommended
  `unclear`, because "before the sleep test" comes from LCD L33718, which is still pending, and ADR
  005 says abstain; AHI/RDI strictly between 14 and 15 *(decision 4, approved; ADR 028)*, recommended `unclear`,
  because NCD 240.4 B.5 as written covers neither (checklist note) and the reviewer should decide.
- **Checks:** unit tests per check type; feeding the answer key's gold field values through the checks
  reproduces the answer key's criterion labels for all 192 cases (this separates rule errors from
  extraction errors); service-term check passes.
- **Depends on:** step 3 (the third status), owner decisions 3, 4, 5.

### Step 7: the readiness pipeline and gap list

- **Decision:** one plain function, pack + documents in, out: criterion verdicts with evidence, the
  case result, a gap list, and a reviewer summary as JSON and Markdown.
- **Reason:** CLAUDE.md invariant: the readiness pipeline is a plain function so tests and evals run
  offline, and the API and worker can call it later unchanged. The gap list gives, per blocking
  criterion: the verdict, why (which field is missing, unusable, conflicting or rejected, with flags),
  the policy reference and exact sentence, and which documents were checked. That is what the
  specialist needs to request the right documentation (target users in the spec).
- **Not in this step:** FHIR QuestionnaireResponse output, because the pack has no Questionnaire yet
  and the DTR version is an open owner question; structured-data Path A, because the FHIR layer is
  Stage B. Both are in Stage B.
- **Alternatives:** build the worker or API now (adds infrastructure before the core is measured);
  output Markdown only (not machine-readable for the later UI).
- **Checks:** end-to-end test with a fake LLM on a generated case; one test marked as needing Ollama.
- **Depends on:** step 6.

### Step 8: criterion-level evaluation

- **Decision:** score criterion verdicts and case results with the existing `priorauth_evals.metrics`
  definitions (false-"met" rate, recall on "missing", macro-F1, case accuracy, bootstrap 95%
  intervals), for the LLM path and the regex-field path.
- **Reason:** the same definitions as the v1.1 criterion baseline (false-"met" 0.176 on dev), so the
  numbers are comparable across stages; false-"met" stays the safety headline because a wrong "met"
  makes an incomplete case look ready (ADR 005).
- **Alternatives:** new metrics (breaks comparability).
- **Checks:** results file per system; notes cite only those files.
- **Depends on:** step 7.

### Step 8b: set and record the metric targets (added 2026-12-20, ADR 032)

- **Decision:** after the prompt-v2 dev results (step 4) and the criterion-level dev results (step 8),
  write the targets into an ADR before the freeze: an upper bound on the false-"met" rate (upper end of
  its 95% interval), a lower bound on recall on "missing", and a lower bound on evidence-quote
  correctness; plus the monitoring alert thresholds.
- **Reason:** targets fixed before the test run cannot be bent to fit its numbers; this closes the open
  "set metric targets" task at the point where dev evidence exists.
- **Alternatives:** set targets now (no dev evidence for the LLM yet); set them after the test run (they
  would follow the numbers).
- **Checks:** the targets ADR is dated before the freeze manifest; the test report states pass or fail
  for each target.
- **Depends on:** steps 4 and 8.

### Step 9: freeze, document, and score the test split once

- **Decision:** write a freeze manifest (SHA-256 of the prompt, `fields.yaml`, `checks.yaml`,
  `settings.yaml`, extraction, normalization, grounding and rules code, and the regex baseline), then
  write the README section, then run the test split once: ingestion quality, field scores and
  criterion scores for both systems, plus the unseen formats if step 5 added them.
- **Reason:** the manifest makes "nothing changed after tuning" checkable (the run refuses to start
  if a hash differs); the README is written before the test numbers exist, so its method cannot be
  bent to fit them; the test split is scored once (owner decision C).
- **Number of runs** *(decision 8, approved; ADR 008 amendment)*: ADR 008 says "three runs". Decoding is deterministic here
  (temperature 0, fixed seed), so recommended: one run, plus a determinism check (re-run 10 test cases
  with the cache off and compare outputs); three runs only if outputs differ. Reason: three identical
  runs add no information and cost about 7 extra hours. This needs an ADR 008 amendment if approved.
- **Alternatives:** three full runs as written (about 10 hours); skip the freeze (no proof of no
  post-hoc tuning).
- **Checks:** freeze hashes verified at the start of the run; results files written; limitations
  stated (shared templates unless step 5 added formats; three test cases viewed in Phase 1;
  synthetic data).
- **Depends on:** steps 1 to 8, owner confirmation of the Phase 1 labelling rules and the
  `spotcheck-v3.md` hand check (decision 6).

### Step 10: resume brief

- **Decision:** a short brief written only from numbers in the committed results files, saved in the
  repo and given in chat.
- **Reason:** owner instruction; no claims of production use, real patients or real payer decisions
  (CLAUDE.md invariant).
- **Checks:** every number traced to a results file.

### Step 11: commit and push

- **Decision:** commit and push only when the owner says so; update PR #1 or open a new one as the
  owner prefers.
- **Reason:** standing rule (never commit or push without being asked).

---

## Stage B: hospital deployment (order rebuilt 2026-12-20 from deployment design steps 1 and 2)

Each item gets its own step-by-step plan with decisions before work starts. The order follows what each
piece depends on. The six-step deployment design is complete (ADRs 029 to 034; [docs/deployment/](deployment/)).

1. **Pack lookup with the authorization answer** (ADRs 018, 029): every request needs the right pack and
   the "prior authorization / documentation only / not required" answer; each answer needs a primary
   source (CMS lists now; the synthetic Medicare Advantage plan labelled synthetic). Needs a source for
   the CPAP service code.
2. **FHIR data loading** (deployment step 3): synthetic patients, coverage, orders and documents in HAPI
   FHIR, so the pipeline reads data the way it would from an EHR.
3. **Case API, job table and worker** (ADRs 021, 023, 030): one case per order, background checks,
   versions, audit log.
4. **FHIR write-back** (ADR 030): Task and summary document; verify write behaviour first.
5. **Case app with SMART launch** (ADRs 029, 030): needs the identity decision from deployment step 5.
6. **Order-entry check (CDS Hooks)** (ADRs 029, 030): the lookup from item 1 exposed at order signing.
7. **Statuses after attestation, deadlines and the request-for-information loop** (ADR 030).
8. **Power Apps dashboard over the API** (ADRs 015, 029): queue, deadlines, KPIs; needs the gateway
   items verified.
9. **Structured-data path, Questionnaire and QuestionnaireResponse** (ADRs 010, 011, 012): needs the US
   Core and DTR version decisions.
10. **Phoenix tracing; packaging and governance** (ADRs 006, 014): Docker Compose, Terraform validate/plan
    only, model card, validation report, monitoring plan.
11. **Facet joint pack** (ADR 020): when its LCD text is traced.
12. **Optional agent** (ADR 016): only if an ablation shows it lowers "unclear" without raising
    false-"met".
13. **End-to-end demonstration on the simulator** (ADR 034): order signed, order-entry card, background
    check, work item, case app, attestation, package, payer response, dashboard, with synthetic cases from
    both payers. Reason: proves the integration works end to end, which documents alone cannot.
14. **Rollout playbook** (ADR 034): assembled from deployment step 6 (phases, roles, training, policy
    upkeep, baseline, switching off) for a site to use.

---

## Owner decisions (all approved as recommended, 2026-12-20)

| # | Decision | Recommendation | Reason | Needed before |
|---|---|---|---|---|
| 1 | Add a "mentioned without a usable value" status | Add it | Five labelled-unclear profiles cannot be represented otherwise; reviewers need it | Step 3 |
| 2 | Power for model runs | Mains power | Battery throttled generation to 2.5 tokens/s and stopped the run | Step 1 |
| 3 | Visit on the same day as the test | `unclear` | "Before the test" is LCD-pending; ADR 005 | Step 6 |
| 4 | AHI/RDI strictly between 14 and 15 | `unclear` | NCD B.5 covers neither range; reviewer decides | Step 6 |
| 5 | Where check declarations live | New `checks.yaml` in pack v1.2 | Changes no existing file; no 11 MB dataset copy | Step 6 |
| 6 | Phase 1 field-labelling rules and `spotcheck-v3.md` hand check | Owner reviews | The answer key is the ruler for every score | Step 9 |
| 7 | Prompt tuning budget | At most 4 rounds on the 23-case subset | Limits overfitting and time (about 50 minutes per round) | Step 4 |
| 8 | Test runs (ADR 008 says three) | One run plus a 10-case determinism check | Deterministic decoding; three identical runs add nothing | Step 9 |
