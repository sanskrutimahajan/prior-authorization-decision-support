# Prior-auth AI layer: notes for Claude Code

Binding spec: "Prior-Auth AI Layer — Build Handoff" (2026-11-19, generality revision: general engine +
policy packs). The owner pasted it in chat; `docs/HANDOFF.md` does not exist in this repo yet.
Decisions live in docs/adr/; architecture in docs/architecture.md; case workflow in docs/workflow.md.
Never commit, push or configure a git remote unless the user explicitly says so.
Never claim tests or evals passed without running them.

## Binding working rules (from the spec)
1. Provider-side tool for hospital / health-system staff who prepare prior-auth requests (DTR role).
   Not a payer tool; no coverage determinations, no clinical advice.
2. No invented facts: every external fact in code comments, docs or README links to a primary source
   (HL7 IG, eCFR, CMS, FDA). Criteria come only from NCD/LCD text. Design choices go in an ADR.
3. Check before changing: report what the repo does now, propose the change, wait for approval.
4. One task at a time: after each task show what changed, run the tests, stop for review.
5. Do not move, rename or delete existing files without asking.
6. Local only: Ollama with Qwen 2.5 7B; no paid APIs; no patient data to any third-party model provider.
7. Ask when the spec is silent; do not fill gaps with assumptions.
8. Keep this file in sync with the spec's binding rules when the spec changes.

## Generality rules (from the spec)
The system is a general prior-auth documentation-readiness engine for medical-benefit services
(equipment, procedures, imaging) across payers. Prescription-drug prior auth is out of scope.
1. All service- and payer-specific content lives in versioned policy packs under
   `packs/<payer>/<jurisdiction>/<service>/<version>/`; the engine has no service-specific code.
   A pack holds: FHIR Questionnaire; criteria definitions (check type, parameters, extraction path,
   FHIR resource types, look-back window, policy reference, exact source sentence); fact-extraction JSON
   schemas and prompts; hashed policy snapshots; effective dates and service codes; case-generator
   config, test cases and answer key.
2. Pack selection key: payer + jurisdiction or plan + service code + date of service. Exactly one pack
   may match; zero or several matches fail loudly.
3. Rules are reusable check types (number vs threshold, date order/window, condition documented,
   category match, who performed/ordered, AND/OR combination), not per-criterion code. A new type must
   be general. Final set is confirmed after the facet joint criteria are traced.
4. Adding the facet joint pack must need zero engine changes; any change needed is logged and moved into
   the general layer.
5. A CI check fails if service-specific terms (e.g. "CPAP", "AHI", "facet") appear in engine code outside
   `packs/`.
6. Evals are reported per pack and combined.
7. No runtime policy retrieval: the checklist is selected by lookup, as in DTR. Policy text stays attached
   to each criterion as its citation.
8. v1 packs: Medicare CPAP for OSA (initial coverage), first; Medicare facet joint interventions, second.
   The facet joint pack waits until its LCD text is traced; never invent its criteria.

## Status
Phase 1 mostly done: checklist cpap-v1.1, NCD 240.4 snapshot, dataset cpap-ds-v2 frozen (96 dev / 96 test),
regex baseline scored on dev, ADRs 001-024 and the ADR 001 amendment written (025-026 are rejected
alternatives).
Open Phase 1 tasks: confirm CPAP-01 against LCD L33718 (labels change → cpap-ds-v3 with a changelog line);
save the LCD snapshot; owner hand spot-check (~10 cases, weighted to hard cases) of
packs/medicare/dme-mac/cpap/v1.1/dataset/spotcheck-v2.md; set metric targets (timing decided: extraction plan
step 8b, after prompt-v2 dev results, before the freeze; ADR 032).
Owner-ordered steps 1-4 done (2026-11-19): CLAUDE.md synced, ADRs 017-024 written, audit approved, pack
restructure done. Pack layout (owner-approved): `packs/medicare/dme-mac/cpap/v1.1/` holds `checklist.json`
(snapshot paths relative to the pack), `policies/` (NCD snapshot + manifest) and `dataset/` (cases,
answer keys, split-v2.json, manifest, roster, spot-check sheet, README). Eval results and notes go in
per-pack folders, `evals/{results,notes}/medicare-dme-mac-cpap-v1.1/`. `data/generated/` (raw Synthea,
gitignored) stays shared. `config/settings.yaml` `packs.default` is used only by the offline harness
until pack selection (ADR 018) exists; `priorauth_datagen.paths` resolves the harness paths.
The CPAP generator, roster filter and regex baseline stay in the harness packages (outside the engine,
not scanned); make them read pack config when the facet pack needs it, and log that change. Hard-case
tags are plain strings in the engine schema; the CPAP generator declares its tags (`HardCase` enum).
CI service-term check: tests/unit/test_service_terms.py scans `src/priorauth/**/*.py` for whole words
from `config/service-terms.txt` (also a named CI step).
Extraction stage (owner request 2026-11-21; five phases, stop after each). Approved decisions: (A) adherence
notes are not generated, no adherence fields or criteria until LCD L33718 is traced; (B) new pack folder
`packs/medicare/dme-mac/cpap/v1.2/` (v1.1 untouched), dataset `cpap-ds-v3`, same cases, labels and split;
(C) dev only until everything is frozen, then one test run covering field and criterion results;
(D) dependencies pypdfium2, Pillow (engine), reportlab (dev), httpx (Phase 3); Tesseract is a system
binary (CI needs `apt install tesseract-ocr`); (E) no retrieval in this stage (documents are short).
Phase 1 done (2026-11-21): checklist cpap-v1.2 = v1.1 + per-criterion `fields`; `extraction/fields.yaml`
(17 fields, `priorauth.schemas.fields`, loader + `binding_errors` in `priorauth.policy.fields`);
gen-2.0 (`priorauth_datagen.generator2`, `paged`, `generate_docs`, `spotcheck_docs`) reuses gen-1.1's
case plan and facts; answer key adds `documents` (page text, rendering), `field_mentions`,
`field_answers` and `PlantedSpan.page`; `keys_digest` uses `exclude_unset` so v2 hashes are unchanged.
`packs.default` stays v1.1 (the regex baseline reads it).
Phase 2 done (2026-11-21): `priorauth.ingest` (`pdf.ingest_pdf`: text layer, else OCR when a page has
< `ingest.min_text_chars` non-space chars; `tesseract.TesseractOcr` via subprocess, psm 4 at 300 dpi,
chosen by `priorauth_evals.ocr_settings_sweep` on 40 dev scanned pages); eval harness:
`priorauth_evals.ingested.ingest_case` (cache in .cache/ingest), `textmatch` (bit-parallel edit
distance, approximate quote search), `run_ingest_quality`. Dev results and notes in
evals/{results,notes}/medicare-dme-mac-cpap-v1.2/. CI installs tesseract-ocr.
Phase 3 done (2026-11-22): `priorauth.llm.ollama.OllamaProvider` (httpx, `/api/chat` with JSON-schema
`format`, temperature/seed/num_ctx from settings, digest from `/api/tags`) and `llm.cache.CachedProvider`
(.cache/llm); `priorauth.extraction` (`schema`: per-doc-type JSON schema + Pydantic model +
instructions from fields.yaml; `normalize`: dates/units/integers/names/categories, OCR cleanup,
leading-number rule, `value_in_quote`, `item_in_quote`; `extract`: repair attempt, grounding via
`priorauth.grounding.locate`, merge, validations); output schemas in `priorauth.schemas.extraction`;
fields.yaml gained `normalize_as` and `validations` (CPAP-01 "before the test" is LCD-pending, labelled
so). Prompt `packs/.../v1.2/prompts/extract-v1.md` (not yet used in a scored run). Harness:
`run_extraction` (runs/ gitignored), `extraction_smoke`. Smoke on 5 dev cases: 97 correct values,
33 correct not-found, 18 misses, 1 wrong value (OCR), 28.3 s per model call. Next: Phase 4 evaluation
+ baseline (dev tuning, then one test run after Phase 5).
Phase 4 in progress (2026-11-22): `priorauth_evals.field_eval` (definitions in its docstring and in
every output file), `baselines/regex_fields` (same validation path as the model via
`extraction.extract.validate_output`), dev run `dev-extract-v1` running.
Audit 2026-11-22 (owner asked to re-check everything). Fixed: adherence wording now matches NCD 240.4
B.1 (12-week initial period, continued coverage only if the beneficiary benefits; the NCD does not say
how benefit is documented); removed an unsourced algorithm attribution; FHIR DocumentReference claim
now links the R4 spec; "optimistic OCR rates" labelled an expectation; "missing evidence" redefined
from the answer key (fields read by blocking criteria that no document states) instead of a frequency
rule; exact-match P/R/F1 added; person names in "Last, First" order handled; prompts longer than
`llm.max_prompt_chars` are refused (Ollama truncates silently); smoke file states its timing source.
Known limitations to state in every report: (1) the author of the document templates also wrote the
regex baseline and the prompt, and dev and test share the same templates, so test measures new cases,
not new formats; (2) while verifying gen-2.0 in Phase 1, field gold for three test cases (cpap_007,
cpap_009, cpap_020) was printed; nothing was tuned on them; (3) "committed" result files are files in
the repo's results folders; nothing is committed to git until the owner says so.
Plan for the remaining work, APPROVED 2026-12-20 with all eight recommended decisions:
docs/plan-extraction-stage.md (Stage A steps 1-11 with decision, reason, alternatives, checks).
Decisions: (1) third field status "mentioned without a usable value" (ADR 027; answer keys -> cpap-ds-v3.1,
PDFs and split unchanged); (2) model runs only on mains power; (3) evaluation on the same day as the
test -> unclear and (4) AHI/RDI strictly between 14 and 15 -> unclear (ADR 028); (5) check declarations
in a new pack v1.2 file `checks.yaml`, field outcome -> verdict mapping per ADR 028/005; (6) owner
reviews the Phase 1 labelling rules and spotcheck-v3.md before the test run; (7) prompt tuning at most
4 rounds on a 23-case one-per-profile dev subset; (8) test split: one run plus a 10-case determinism
check (ADR 008 amendment). Next: step 1 (resume dev-extract-v1 on mains power).
Hospital-deployment direction (owner 2026-12-20: "I want it the way a hospital executes; okay with changes").
Decisions: (a) cases are worked in an EHR-launched SMART on FHIR app plus CDS Hooks at order entry;
Power Apps stays as the auth team's queue/KPI dashboard; (b) pilot CPAP now (Original Medicare: no prior
auth, documentation check; a synthetic Medicare Advantage plan: prior auth, same NCD/LCD criteria per
CMS-4201-F), facet joint next (Original Medicare OPD prior auth since 2023-07-01) once its LCD is
traced; (c) Stage A continues while the six-step deployment design is written (docs/deployment/).
Verified 2026-12-20 on cms.gov: E0601 is not on the DMEPOS Required Prior Authorization List
(updated 2026-07-29, 82 codes). Step 1 APPROVED 2026-12-20: docs/deployment/01-intended-use.md; ADR 029
and amendments to ADRs 007, 009, 015, 021; both READMEs reframed (scope table added). Step 2 APPROVED 2026-12-20 (decisions: server-rendered case app in the Python API; background check on
order save via subscription, polling fallback; auth number and dates in the case store, Power Apps
read-only): ADR 030; architecture.md, workflow.md, README diagram and plan Stage B (new order, 12 items)
updated. Step 3 APPROVED 2026-12-20 (ADR 031): US Core 6.1.0 (answers the open question); E0601 sourced
(CMS Master List, LCD L33718 coding table); `pack.yaml` lookup contract; synthetic data loaded into HAPI
as transaction bundles with 50/50 Original Medicare / synthetic MA payers (cpap-ds-v3.2), validated
against US Core 6.1.0; CPT as codes only with the AMA notice. Step 4 APPROVED 2026-12-20
(ADR 032, ADR 014 amended): hazard controls (OCR page image beside quotes, launch-context match, sourced
order-entry answers), metric targets set after prompt-v2 dev results and before the freeze (new plan step
8b), change control with regression on the frozen dev set, shadow then assisted at a site, error
reporting on every finding. Step 5 APPROVED
2026-12-20 (ADR 033; ADRs 013, 024 amended): one internal user directory linking the EHR user (fhirUser)
and the Entra user to one role; SMART Backend Services for the worker; audit includes worker access and
order-entry lookups; summary author is a FHIR Device. The file caches under .cache/ (LLM, ingest) hold
document text and are allowed ONLY with synthetic data; in a deployment they live in PostgreSQL.
Step 6 APPROVED 2026-12-20 (ADR 034): pilot phases with exit criteria, roles,
policy upkeep, baseline, switching off; this project delivers a runnable end-to-end demo on the simulator
and a rollout playbook (Stage B items 13-14). THE SIX-STEP DEPLOYMENT DESIGN IS COMPLETE (ADRs 029-034).
Stage A step 1 DONE 2026-12-20 (dev-extract-v1: 96 cases, no failed calls, 25.0 s/call). Step 2 DONE:
LLM v1 field F1 0.874 (P 0.972, R 0.795) vs regex 0.977; LLM better on correct "not found" (0.996) and
quote correctness (0.997); notes evals/notes/medicare-dme-mac-cpap-v1.2/phase4-v1-dev.md. Pending owner
decision: approximate quote grounding on OCR pages (before step 4). Step 3 DONE and APPROVED 2026-12-20 (ADR 027):
answer keys cpap-ds-v3.1 (gen-2.1; 46 unusable mentions, 42 case-level `unusable` answers; PDFs and split
unchanged); `extraction.output_schema_version` (1 default = found/not found; 2 = status found |
mentioned_without_value | not_found); `unusable` in ExtractedValue/FieldResult, validator, merge;
field_eval scores unusable detection apart from values and records the answer-key version from
dataset-manifest.json. v1 and regex re-scored on v3.1: value scores unchanged, unusable detected 0 of
21 for both; notes step3-unusable-status.md. OCR quote grounding DECIDED 2026-12-20 (owner: allow on
OCR pages; ADR 036): exact first, then approximate on OCR-read pages only within
`extraction.ocr_quote_max_error_rate` 0.10, unique best match, page text stored, flag `approximate_quote`;
search in `priorauth.grounding.approx` (textmatch re-exports it). v1 replay: ungrounded 30 -> 8,
21 values recovered, all correct; F1 0.874 -> 0.881; notes ocr-approximate-grounding-dev.md. Next:
step 4 (prompt extract-v2, output schema version 2), compared with the approximate-grounding v1 numbers.
Model independence (owner-approved 2026-12-20, ADR 035; ADR 001 amended): `priorauth.llm.factory.make_provider`
picks `ollama` or `openai_compatible` from `llm.provider`; settings split into general + per-provider blocks
(Ollama options and cache keys unchanged); OpenAI-style adapter with structured_output json_schema /
json_object / prompt_only and a required `model_version`; factory refuses non-local model servers unless
listed in `llm.allowed_hosts`; tests/unit/test_llm_isolation.py fails if code outside priorauth/llm/ (and
config.py) imports an adapter or names a model server; `run_extraction --settings <file>` runs any config.
Default model unchanged (binding rule 6).
Unseen-format test set (owner 2026-11-22: "if needed then only add"): add it only if the final dev
results leave the LLM-vs-regex comparison uninformative (regex F1 within the LLM's 95% CI or above
it). If added: freeze extraction first (hash manifest), then write new templates for the 96 test
cases only, in a separate folder; scored once with the test run.
Still awaiting the owner (plan decision 6, before the test run): review of the Phase 1 field labelling
decisions (dataset README) and the hand spot-check of spotcheck-v3.md.
Docs synced to the spec architecture (2026-11-19): docs/architecture.md, docs/workflow.md, README.md,
../README.md (AI section only), ADR 001 amendment.

Phases (spec): 1 data and answer key; 2 FHIR layer, pack layout and selection, check types, structured and
LLM extraction, grounding, retrieval, eval harness, Phoenix, facet joint pack; 3 reviewer workflow and
safeguards; 4 packaging and governance (Compose, Terraform for Azure validate/plan only, never apply);
5 Power Apps integration; 6 optional agent ablation.
Note: the older docs/phase-plan.md (pre-spec, different ADR numbers) was deleted 2026-12-24 (owner-approved); the spec wins.

## Architecture decision (owner, 2026-11-19): the spec wins
The spec's architecture applies: FastAPI API (single entry point; authorizes and audits every access,
including views), worker, HAPI FHIR, PostgreSQL + pgvector (cases, verdicts, evidence, versions, audit
log, job table, LLM cache, embeddings, full-text), Ollama, Phoenix; Power Apps reaches the API through a
custom connector and the on-premises data gateway (ADR 015); identity via Entra ID tokens and app roles
(spec ADR 024). The earlier repo decisions (repo ADR 017 Dataverse as system of record, repo ADR 018
worker polls Dataverse, the Dataverse-based ADR 013 revision with approaches A–D) are superseded.
The Dataverse ADRs were renumbered to 025/026 and marked rejected (owner-approved); ADRs 001, 013, 015
are back to the spec design; architecture, workflow and both READMEs were updated to match.

## Spec corrections accepted by the owner (2026-11-19)
Where the spec's wording differs from these, follow these (sources in the cited ADRs):
- DTR does not require the provider to "grant permission" before sharing; it says human review is likely
  needed. Attestation is our own design (ADR 012).
- CMS-0057-F: the Prior Authorization API date is 2027-01-01; other provisions start 2026-01-01. CMS
  recommends (does not require) CRD 2.0.1, DTR 2.0.0, PAS 2.0.1 (ADR 009).
- FD&C §520(o)(1)(A) is cited from the statute on govinfo; no FDA guidance link (ADR 009).
- Joint Commission/CHAI guidance is cited as "2025"; the September release date is unconfirmed (ADR 014).
- The 71.2% insufficient-documentation figure applies to positive airway pressure devices (ADR 007).
- NCD 240.4 sections are B.5.a / B.5.b (the spec says B.5.1 / B.5.2); CPAP-07 wording follows the NCD
  ("thoracoabdominal movement or airflow").
Still open (ask, don't decide): DTR version to target (2.0.0 vs 2.2.0); Entra tenant
for app roles; whether the Power Apps plan includes custom connectors and the gateway (still unverified
for this environment); whether Entra tokens pass through a gateway connection (unverified); the MAC
covering Massachusetts and its facet joint LCD.

## Commands
- `uv sync`, `uv run pytest --cov`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`
- `uv run python -m priorauth_evals.run_baseline --split dev` (test split needs `--milestone`)
- Dataset regeneration: see packs/medicare/dme-mac/cpap/v1.1/dataset/README.md (the split is frozen; a new dataset gets a new version)

## Invariants
- The system never approves, denies or submits. Case result is `documentation_complete` /
  `documentation_incomplete`. Intended use: administrative documentation support.
- Model inference is local; no third-party LLM provider receives patient data. The readiness pipeline is a
  plain function (pack + FHIR data in, results out), so tests and evals run offline.
- FHIR R4 / US Core in and out: Patient, Condition, Observation, DocumentReference, ServiceRequest,
  Coverage. Output is a draft QuestionnaireResponse plus a gap list (ADR 010, 012).
- Structured data first: Path A deterministic FHIR queries; Path B LLM only for remaining criteria and only
  relevant narrative documents. Each verdict records its path (ADR 011).
- Minimum necessary: each criterion declares its resource types and look-back window; nothing else loads.
- Only extraction calls the LLM, via `priorauth.llm.base.LLMProvider`. The LLM extracts facts, not
  verdicts. Thresholds, dates, AND/OR logic, grounding are Python check types. `rules/` keeps 100%
  branch coverage.
- Only "met" satisfies case logic; "unclear" never counts as met. A "met" verdict needs a quote.
  The model returns chunk ID + quote; the validator computes offsets; quote not found → "unclear".
- Access audit: the API logs every view, edit and attestation (who, which patient, what, when) in an
  append-only log separate from application logs. Roles: prior-auth specialist, clinician.
- A re-check runs the whole case, saves a new version, and never overwrites an answer a person edited or
  entered (shows the new suggestion beside it). Attested cases cannot be edited.
- Answers are tagged auto-filled / edited / manual, encoded with the DTR `information-origin` extension
  (`auto-client` / `override` / `manual`). A case is final only after a clinician-role user attests (user,
  time, hash of what was attested); attestation is this project's design choice (ADR 012).
- Criteria cite NCD/LCD text only; confirmed sentences must appear verbatim in a hashed snapshot.
  Snapshots and used prompt files are never edited: new versions instead.
- Model, prompts, thresholds, paths live in config/pack/prompt files, not code.
- Answer keys and the test split are evaluator-only; never feed them to prompts or pipeline code.
  Iterate on dev; score test once per milestone. `priorauth` must not import `priorauth_datagen` or
  `priorauth_evals` (AST test in tests/unit/test_isolation.py). Don't read test-split cases while tuning.
- Baselines: (a) regex, (b) LLM-only whole chart, (c) structured-path only, (d) full system.
- The agent (phase 6) is optional and kept only if it lowers "unclear" without raising false-"met".
- Synthetic data is treated as PHI: logs carry IDs, not patient text; traces stay local.
- Do not claim real patients/payers/decisions, clinical validation, production use, or unmeasured metrics.
