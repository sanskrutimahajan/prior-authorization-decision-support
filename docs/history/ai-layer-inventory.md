# ai-layer inventory (migration Stage 1)

Date: 2026-12-25. Source: tag `archive/ai-layer-snapshot` (commit df3629c), folder `ai-layer/`.
PR #1 head is kept as tag `archive/ai-layer-pr1` (59fa1cd).

This file reports facts from the code, tests and committed result files only. A claim marked
**unbacked** appears in the ai-layer README or docs but has no test or result file to support it.
Nothing here changes ai-service. PLAN.md stays the source of truth: every port below goes into
an existing PLAN.md phase. Anything that would change the stack, scenarios or phase order is
listed under [Proposals](#8-proposals-need-owner-approval) and is not adopted.

## Owner decisions (2026-12-25)

- Ports 1-8 in section 9 approved, in that order; they are tasks in PLAN.md Phases 1-3.
- Second scenario: knee MRI stays (P-S1 rejected). CPAP archived.
- P-R1 approved: approximate quote matching on OCR-read pages only, fixed similarity threshold,
  quote flagged as approximate and shown to the reviewer; text-layer documents stay verbatim
  (Phase 3).
- P-R2 approved as warning code `MENTIONED_NO_VALUE` (value null, quote empty; never on the same
  field as UNIT_MISMATCH or RANGE_STATED).
- P-E1 (held-out document formats in test) and P-E2 (targets before the test run) approved.
- All other proposals rejected.
- The 150-note split was frozen before any model run (`ai-service/evals/splits.py`).
- ADRs 004, 005, 008 and 032 adapted as ai-service ADRs 001-004 (`ai-service/docs/adr/`); the
  FHIR / Da Vinci / deployment material condensed into `docs/design/interoperability-and-deployment.md`
  (design only).

Checks run on the snapshot (2026-12-25, Python 3.12, uv, Tesseract installed):

| Check | Result |
|---|---|
| `uv run --frozen pytest` | 220 passed, 2 deselected (integration, need a running Ollama), 0 skipped |
| `ruff check` | passed |
| `ruff format --check` | 148 files already formatted |
| `mypy --strict` | no issues in 54 source files |

All evaluation results in the snapshot are on the **dev** split. No test-split run exists.

---

## 1. What is built and tested

### Built and tested

| Area | Code | Tests (evidence) |
|---|---|---|
| Pack schemas and loading (checklist, fields, policy text) | `src/priorauth/schemas/`, `src/priorauth/policy/` | `test_schemas.py`, `test_fields_schema.py`, `test_answer_key_ext.py`; contract tests `test_policy_contract.py`, `test_dataset_contract.py`, `test_dataset_v3_contract.py` read the committed packs |
| Case logic (AND/OR of criteria, field status to criterion status) | `src/priorauth/rules/case_logic.py` | `test_case_logic.py` |
| Extraction call + validation of model output | `src/priorauth/extraction/` | `test_extract.py` (recorded responses) |
| Quote grounding: normalisation, location, approximate match (Myers bit-parallel edit distance) | `extraction/normalize.py`, `grounding/locate.py`, `grounding/approx.py`, `src/priorauth_evals/textmatch.py` | `test_normalize_locate.py`, `test_grounding_approx.py`, `test_textmatch.py` |
| OCR ingestion (Tesseract, text-layer first, page cache) | `src/priorauth/ingest/` (`pdf.py`, `tesseract.py`) | `test_ingest.py` with a fake OCR; one test runs real Tesseract |
| Local LLM providers (Ollama native + OpenAI-compatible), response cache | `src/priorauth/llm/` | `test_ollama.py`, `test_llm_providers.py`; 2 integration tests (deselected by default) |
| Isolation (engine never imports evals / test data) | AST tests | `test_isolation.py`, `test_llm_isolation.py` |
| Service terms list | `config/service-terms.txt` | `tests/unit/test_service_terms.py` |
| Field-level evaluator (P/R/F1, exact vs normalised, quote correct, correct not-found, bootstrap CIs) | `src/priorauth_evals/field_eval.py`, `metrics.py` | `test_field_eval.py` (end to end), `test_metrics_and_baseline.py` |
| Regex baseline (CPAP fields) | `src/priorauth_evals/baselines/regex_fields.py` | `test_regex_fields.py`, `test_metrics_and_baseline.py` |
| Synthetic data generators (text cases, PDF and scanned-fax pages) | `src/priorauth_datagen/generator2.py`, `paged.py` | `test_generator.py`, `test_generator2.py`, `test_paged.py` |
| Synthea roster selection | `src/priorauth_datagen/roster.py` | `test_roster.py` |
| Frozen split + answer-key hashes | split files under `packs/medicare/dme-mac/cpap/v1.*/dataset/` | dataset contract tests check per-split SHA-256 of answer keys |

Committed result files (all dev, CPAP pack v1.2, dataset cpap-ds-v3 / v3.1):

| Run | Precision | Recall | F1 | File |
|---|---|---|---|---|
| Regex baseline | 0.9975 | 0.9581 | **0.9774** | `evals/results/medicare-dme-mac-cpap-v1.2/field-eval-dev-regex-fields-v1-cpap-ds-v3.1.json` |
| LLM extract-v1 (qwen2.5:7b-instruct, 96 cases) | 0.9717 | 0.7947 | 0.8743 | `…/field-eval-dev-llm-extract-v1-cpap-ds-v3.1.json` |
| LLM extract-v1, OCR + approximate grounding | 0.9721 | 0.8048 | 0.8806 | `…/field-eval-dev-llm-extract-v1-ocr-approx-cpap-ds-v3.1.json` |
| Prompt tuning r0–r3 (23-case dev subset) | — | — | 0.8756 → 0.8938 → 0.9448 → 0.9730 | `evals/tuning/*/field-eval-tune-r*.json` |

Facts worth stating plainly:
- The regex baseline beats the LLM on dev (0.977 vs 0.874). The best tuned prompt (extract-v2.2,
  0.973) was measured on a 23-case subset only; it was **never run on the full 96 dev cases**.
- There is no test-split result, so ai-layer has no reportable headline number.

### Built, not tested

- `priorauth_datagen` dataset module, the `run_*` CLIs, `tuning_subset`, `extraction_smoke`, the `main()`
  entry points of `generate` / `generate_docs` / `roster`, and the spot-check scripts.
- Spot-check sheets (`spotcheck*.md`) exist but the "Label OK?" column is empty: labels were
  not human-reviewed.

### Designed only (no code)

- Criterion verdicts: the `CriterionVerdict` schema exists but nothing in `src/` builds one.
  Thresholds, date windows and the final "met / not met / unclear" step are not implemented.
- Pack selection by payer / jurisdiction / date (ADR 018) and service + payer layering (ADR 017).
- Phoenix tracing (ADR 006): no Phoenix or OpenTelemetry import anywhere in `src/` or `tests/`.
- Facet joint pack (ADR 020): only the ADR exists. No pack, policy text, fields or cases.
- FHIR R4 / US Core, QuestionnaireResponse, Da Vinci CRD/DTR/PAS, HIPAA safeguards, Entra
  identity, job table, EHR launch, pilot plan (ADRs 010–013, 023–024, 029–034, deployment docs 01–06).
- API, case store, patients and retrieval packages: empty, removed in the snapshot.

### README / docs claims that are unbacked

- Rules-engine docstrings describe thresholds and date checks that are not implemented.
- `plausible_range` is described as "flagged"; the code rejects the value.
- LLM vs regex comparison in the README points at notes, not at the result JSON above.
- Latency is stated two ways: 28.3 s/call (smoke notes) and 25.0 s/call (dev run notes). Neither
  is in a result file.
- LCD L33718 is referenced as a source, but it was never snapshotted (automated fetch was
  blocked), so there is no hashed copy to check citations against.

---

## 2. ADRs

Status comes from `docs/adr/README.md` where the ADR has no Status line (001–014, 016–024).
"Conflicts" names the PLAN.md decision it contradicts.

| ADR | Decision (one line) | Recommendation |
|---|---|---|
| 001 | Local LLM only, provider-agnostic | CONFLICTS: PLAN.md uses Azure OpenAI as primary; ai-service already has azure + local (PR #3) |
| 002 | Criteria only from Medicare NCD/LCD text, cited by section | ADAPT: hashed policy snapshot + verbatim-citation contract test (Phase 2) |
| 003 | Synthetic patients, planted evidence as answer key | ADAPT: already ai-service's approach; take the "answer key hash" idea |
| 004 | LLM extracts, Python applies thresholds/dates/logic | PORT: matches ai-service; make it an ADR |
| 005 | Abstain ("unclear") rather than guess | ADAPT: add a false-"met" rate metric (Phase 1/2) |
| 006 | Arize Phoenix for tracing | CONFLICTS: PLAN.md uses Application Insights / OpenTelemetry on Azure |
| 007 | CPAP first | ARCHIVE: lumbar ESI is the primary scenario |
| 008 | Dev/test split fixed before building | ADAPT: frozen manifest, label hashes, single test run, determinism check (Phase 1) |
| 009 | Provider-side documentation-readiness tool in the DTR role | CONFLICTS (partly): PLAN.md output is a reviewer suggestion + provider request letter, not a DTR tool |
| 010 | FHIR R4 / US Core data model | ARCHIVE → design note only |
| 011 | Structured data first, LLM only for narrative | ARCHIVE (ai-service input is notes) |
| 012 | Draft QuestionnaireResponse + attestation | ARCHIVE → design note only |
| 013 | HIPAA technical safeguards built in | ARCHIVE (synthetic data only; Phase 5 covers secrets/identity) |
| 014 | Governance artifacts in the repo | ADAPT (optional, Phase 6): intended use, out-of-scope list, hazard table |
| 015 | Power Apps via on-premises data gateway | CONFLICTS: PLAN.md uses Container Apps + custom connector |
| 016 | LangGraph agent optional | CONFLICTS: PLAN.md Phase 4 uses Microsoft Agent Framework |
| 017 | Policy packs, engine has no service-specific code | ARCHIVE as written (over-scoped); the pack folder idea is covered by ai-service `config/` + Phase 2 |
| 018 | Pack selection by payer/jurisdiction/service/date | ADAPT: "fail loudly on 0 or many matches" rule only |
| 019 | Rules as reusable check types | ADAPT: limit to `boolean` / `min_number` for Phase 2 |
| 020 | Facet joint as second pack | ARCHIVE (not started); see section 5 |
| 021 | Components | CONFLICTS: different stack (no Azure, no Power Platform) |
| 022 | No runtime policy retrieval | CONFLICTS: PLAN.md Phase 2 is policy RAG |
| 023 | PostgreSQL job table | ARCHIVE |
| 024 | Entra ID tokens and app roles | ARCHIVE (Phase 5 decides identity on its own terms) |
| 025 | Dataverse as system of record (rejected) | ARCHIVE; note it also contradicts PLAN.md, which uses Dataverse |
| 026 | Worker polls Dataverse (rejected) | ARCHIVE |
| 027 | Status "mentioned without a usable value" (with a quote) | CONFLICTS: ai-service rule is null value ⇔ empty quote. Could become a warning code instead |
| 028 | Check declarations; field status → verdict | ADAPT: "a rejected or invalid value never counts as met" (Phase 2) |
| 029 | EHR-launched app, check at order entry | CONFLICTS: PLAN.md uses Power Apps |
| 030 | Workflow and EHR integration | ARCHIVE |
| 031 | Data contracts with the EHR | ARCHIVE |
| 032 | Safety controls, change control, shadow mode | ADAPT: change control + regression eval + targets set before the test run (Phase 1/6) |
| 033 | Security, identity, data protection | ARCHIVE |
| 034 | Pilot and rollout | ARCHIVE |
| 035 | Model-independent provider layer, local only | ADAPT: record exact model identity (digest) in run records + isolation test. Drop "local only" |
| 036 | Approximate quote grounding on OCR pages | ADAPT as a **proposal** (Phase 3): relaxes the verbatim rule for OCR text; needs owner decision |

---

## 3. Reusable components

Effort: S ≈ under a day, M ≈ 1–3 days, L ≈ more.

| Component | What it does | Files | Tests | Deps | Effort | PLAN.md phase |
|---|---|---|---|---|---|---|
| Field-level evaluator | Per-field P/R/F1, exact vs normalised, quote correct, correct not-found, bootstrap CIs, JSON output | `src/priorauth_evals/field_eval.py`, `metrics.py` | yes | stdlib | M (re-target to ai-service `ExpectedEvidence`) | Phase 1 |
| Regex baseline | Deterministic field extractor as a baseline to beat | `src/priorauth_evals/baselines/regex_fields.py` | yes | stdlib | S, but **CPAP-only**: write a new ESI baseline, keep the harness shape | Phase 1 |
| Frozen split manifest | Split file with date, seed, per-split label SHA-256; refuse overwrite without `--force`; `--milestone` gate for test runs; contract test | split files, dataset contract tests, run CLIs | contract test yes; CLI gate no | stdlib | S | Phase 1 |
| LLM response cache + model identity | Cache keyed by prompt/model/params; record Ollama digest in runs; AST isolation tests | `src/priorauth/llm/cache.py`, `test_isolation.py`, `test_llm_isolation.py` | yes | stdlib | S (wrap ai-service `make_model`; don't port adapters) | Phase 1 |
| Local LLM setup | Ollama native + OpenAI-compatible adapters, local-network guard | `src/priorauth/llm/` | yes | httpx | Don't port: PR #3 already covers local models through the OpenAI SDK. Local-network guard conflicts with Azure | — |
| Policy-pack design | Pack schemas, loader, contract tests over committed packs | `src/priorauth/schemas/`, `src/priorauth/policy/` | yes | pydantic, pyyaml | M; no selection, no layering exist | Phase 2 |
| Policy snapshot + citation test | Policy text stored with hash; every criterion cites verbatim text | pack policy files, `test_policy_contract.py` | yes | stdlib | S | Phase 2 |
| Case logic | AND/OR over criteria; field status → criterion status | `src/priorauth/rules/case_logic.py` | yes | stdlib | S (verdict step itself is M/L, never built) | Phase 2 |
| PDF + scanned-fax rendering | Page model with anchors; text-layer PDF; scanned look (rotation, noise, blur) | `src/priorauth_datagen/paged.py` | yes | reportlab, pypdfium2, pillow | S for `paged.py`; M overall. Don't port `generator2.py` (CPAP content); have ai-service's generator emit pages | Phase 3 |
| OCR ingestion | Text layer first, Tesseract fallback, cache keyed by bytes + settings + Tesseract version | `src/priorauth/ingest/` | yes (fake OCR + 1 real) | pytesseract/Tesseract binary, pypdfium2 | S; M with quality/sweep tooling | Phase 3 |
| Grounded-quote matching | Normalise + locate quote; approximate edit-distance match for OCR noise | `src/priorauth/grounding/`, `extraction/normalize.py`, `src/priorauth_evals/textmatch.py` | yes | stdlib | S for approx fallback; M for normalise rules (overlap with ai-service validators) | Phase 3 |
| Phoenix tracing | — | none | none | — | Nothing to port | (Phase 5 uses App Insights) |
| Facet joint pack | — | ADR 020 only | none | — | Nothing to port; LCD L35936 never snapshotted, no criteria traced | see section 5 |
| FHIR / Da Vinci / hospital deployment | Design text | ADRs 010–013, 029–034; `docs/deployment/01–06` (~900 lines) | none | — | One short design note, labelled design only | Phase 6 (docs) |

Packaging note: `priorauth_datagen` imports reportlab, but reportlab is only in the dev dependency group.

---

## 4. Overlaps with ai-service

| Topic | ai-layer | ai-service | Better |
|---|---|---|---|
| LLM provider | Ollama adapters, local only | openai SDK, Azure + Ollama via `LLM_PROVIDER` (PR #3) | **ai-service** (matches PLAN.md stack); take only cache + digest recording |
| Output validation | Grounding module, normalise + locate, approximate match | Pydantic strict validators: null ⇔ empty quote, verbatim quote, units, number words, RANGE_STATED, warning codes | **ai-service** for text notes; ai-layer approximate match is useful only for OCR (Phase 3) |
| Scope / applicability | Pack selection designed, not built | `config/scopes.toml` scope matching (side, level, ICD-10, approach, qualifiers) built and tested | **ai-service** |
| Synthetic data | Synthea roster + CPAP generators, 192 cases, PDFs | Seeded ESI generator, 150 notes, stratified 100/50 split | **ai-service** for content; ai-layer for page rendering |
| Split discipline | Frozen manifest + label hashes + milestone gate | Stratified split with minimums, no hashes or gate | **ai-layer** — port it |
| Evaluator | Field-level P/R/F1 with CIs, regex baseline | Majority baseline | **ai-layer** — port it |
| Policy handling | Pack + verbatim citation contract test | `policy_decisions` in config, no snapshot hash | **ai-layer** idea, adapted |

---

## 5. Scenario plan

- **Lumbar ESI stays primary.** All ai-service work is on it.
- **Second scenario (knee MRI vs facet joint).** ai-layer has no facet material beyond ADR 020:
  no policy snapshot (LCD L35936), no fields, no cases. So the work to add facet joint equals
  the work to add knee MRI. Facet joint overlaps heavily with lumbar ESI (same spine, same
  conservative-care criteria), which makes it a weaker test of whether the system generalises.
  **Recommendation: keep knee MRI as in PLAN.md.** Switching would be a scenario change and needs
  owner approval (listed as proposal P-S1).
- **CPAP: archive.** It is the only scenario with full data in ai-layer, but it is a DME/Medicare
  scenario unrelated to the ESI work. Keep it in the archive tags; no strong reason to bring it.

---

## 6. AUDIT.md (untracked file in the repo root)

- **What it audits:** the whole repo as of 2026-12-24, mostly ai-layer at 59fa1cd plus ~438
  uncommitted changes. 214 lines: a "does it run" table, 26 findings (F-1…F-26), a fix log, a
  claims check, a design-decision check, and interview questions.
- **Main findings:** docs outweighed code (36 ADRs, ~2,760 doc lines vs ~2,100 engine lines);
  READMEs used present tense for unbuilt parts; LLM F1 0.874 < regex 0.977 was not shown.
- **Status (from its fix log, confirmed in the snapshot where checkable):**
  fixed F-1, 3–7, 10, 12, 14–16, 19, 20, 22, 23, 26; partly F-9, 11, 13; deferred F-8, 21;
  open F-2 (owner decision); F-17 needs no deletion; F-18, 24, 25 are not in the fix log.
  The snapshot confirms the deletions (`grounding/validator.py`, empty packages, `phase-plan.md`).
- **Public-safety check:** no `/Users` paths, usernames or emails. It mentions a timezone (IST),
  a shared-notes file name, and an Ollama "breach" note. The interview-questions section is
  personal prep and probably should not go public. Remove these before committing it as
  `docs/history/audit-2026-12.md`.

---

## 7. Repo hygiene

Must **not** go to main (all regenerable by generators from committed seeds or rosters):

| Item | Size | Where it lives now |
|---|---|---|
| 875 synthetic PDFs (264 scanned, 611 text layer) | 5.7 MB (max 40.9 KB) | tracked on the snapshot |
| Answer keys, case JSON, roster | packs v1.1 ~4.7 MB, v1.2 ~12 MB | tracked on the snapshot |
| Synthea output (260 FHIR bundles) | 523 MB | `~/archive/ai-layer-untracked-2026-12-25/` (never committed) |
| `synthea-with-dependencies.jar` | 188 MB | same archive (never committed) |
| `.venv`, tool caches, OCR cache | ~160 MB | same archive |

Rule for ports: generators and scripts produce PDFs, OCR text and run outputs; only small
summary result JSON (as PLAN.md requires) and hand-written files (fields, prompts, policy
snapshots, READMEs) are committed. Add the generated folders to `.gitignore` when the port lands.

Hand-made files worth keeping as reference (not to port as-is): `checklist.json`, `fields.yaml`,
prompts, policy notes, dataset READMEs.

Synthetic personal data: Synthea names, MRNs from a seeded random generator, fictional clinicians.

---

## 8. Proposals (need owner approval)

None of these is adopted. Each would change PLAN.md's stack, scenarios or phase order, or one of
its rules.

| ID | Proposal | Source | Note |
|---|---|---|---|
| P-S1 | Replace knee MRI with facet joint as second scenario | ADR 020 | Not recommended (section 5) |
| P-R1 | Allow approximate quote matching on OCR-read pages | ADR 036 | Relaxes "verbatim quote" rule for OCR text only; flag such quotes |
| P-R2 | "Mentioned without a usable value" as a warning code | ADR 027 | Compatible if it stays a warning, value null, quote empty |
| P-E1 | Held-out document formats in the test set | plan-v2 P8 | Fits Phase 3 eval |
| P-E2 | Set targets before the test run | plan-v2 P12 / ADR 032 | Compatible with PLAN.md; small addition |
| — | Remove Power Apps, Terraform, RAG or the agent; FHIR/SMART; local-only models; new phase order | plan-v2 P1, P2, P4, P5, P9–P11; ADRs 001, 015, 016, 021, 022, 029 | Listed for completeness; **not recommended** — they contradict PLAN.md |

---

## 9. Ranked recommendations (value to an AI Engineer portfolio)

1. **Field-level evaluator + ESI regex baseline** (Phase 1, M). Gives ai-service real P/R/F1 with
   confidence intervals and an honest baseline to beat.
2. **Frozen split manifest with label hashes and a test-run gate** (Phase 1, S). Shows eval
   discipline: test run once, provably untouched labels.
3. **LLM response cache + exact model identity in run records** (Phase 1, S). Reproducible,
   cheap eval reruns on Azure and local.
4. **PDF + scanned-fax rendering from ai-service's generator** (Phase 3, M). Realistic inputs.
5. **OCR ingestion + approximate grounding as an OCR-only fallback** (Phase 3, S–M; grounding
   part needs P-R1).
6. **Policy snapshot hashing + verbatim citation contract test** (Phase 2, S).
7. **Case logic + "rejected never counts as met"** (Phase 2, S).
8. ADRs 004, 005, 008, 032 (adapted) as ai-service ADRs; one design-only note for FHIR / Da Vinci /
   deployment (Phase 6).

Not to port: CPAP content, local-only adapters, Phoenix (absent), facet pack (absent), deployment
docs in full.
