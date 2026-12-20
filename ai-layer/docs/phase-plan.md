# Phase plan: Phases 2–5

Written 2026-11-19, after Phase 1. Every phase ends with a scored test run (three runs, bootstrap 95% CIs)
and an error-analysis note in `evals/notes/`. Items marked **Decision** need the owner's sign-off before
that phase starts. Proposed defaults are given so work is not blocked on wording.

## Decisions to confirm

| # | Decision | Proposed default | Needed by |
|---|---|---|---|
| D1 | Targets for the two primary metrics | False-"met" ≤ 0.05 with CI upper bound ≤ 0.08; recall on "missing" ≥ 0.90. Both must beat the regex baseline (0.176 / 0.859 on dev). | Phase 2 test scoring |
| D2 | Harder messy formatting before any test scoring | Yes: `cpap-ds-v3` with OCR-style line breaks, tables, unlabeled values. Same seed and case IDs. | Phase 2 start |
| D3 | How the model reports evidence location | Model returns the exact quote text; Python finds the offsets. A 7B model cannot count characters. (ADR 009) | Phase 2 start |
| D4 | What the agent is for (Phase 3) | Resolve "unclear" criteria by looking in other sources (FHIR record, other documents) and draft the reviewer summary. Kept only if it beats the fixed pipeline without raising false-"met". (ADR 010) | Phase 3 start |
| D5 | Terraform target | Azure (fits the Power Platform side): Container Apps + Storage. `terraform validate` and `plan` only, never `apply`, so no spending. (ADR 011) | Phase 4 |
| D6 | How Power Apps reaches a local API (conflicts with ADR 001) | On-premises data gateway for the custom connector, so data stays on the machine; fallback is a dev tunnel for a recorded demo with synthetic data only, written up as an ADR 001 exception. (ADR 012) | Phase 5 start |
| D7 | LCD L33718 text for CPAP-01 | Owner saves the LCD text manually; then snapshot, confirm or revise CPAP-01, release `cpap-v1.2` if it changes. | Before Phase 2 test scoring |

---

## Phase 2: Retrieval, evidence extraction, eval harness

**Goal.** The full system (c) runs end to end on a case: retrieve policy text, extract evidence per
criterion with the local LLM, apply Python rules, check grounding, combine into a case result. Score it
against baselines (a) regex and (b) LLM-only.

### Tasks

Policy and retrieval
- [ ] Policy corpus: NCD 240.4, LCD L33718 (after D7), plus distractors so retrieval is a real test:
      NCD 240.4.1 (sleep testing) and NCD 240.2 (home oxygen, also service 2). Snapshot and hash each.
- [ ] Chunk by policy section (with sentence offsets), index with BM25 and a local embedding model via
      Ollama; hybrid rank. Query = criterion requirement text.
- [ ] Retrieval eval: recall@k for the criterion's cited sections.
- [ ] Patient documents: send all of a case's documents (they fit in context). Add patient-side retrieval
      only when documents get long; note this as a known simplification.

LLM and extraction
- [ ] Ollama adapter for `LLMProvider`: JSON-schema output, temperature 0, seed, timeout, retries,
      model digest from `/api/show`.
- [ ] Response cache keyed by `cache_key` (model digest + prompt version + input hash), stored on disk.
- [ ] `prompts/extract/extract-v1.md`: one call per criterion, returns typed facts plus exact quotes
      (e.g. CPAP-04: index type, value, quote; CPAP-01: evaluation date, test date, in-person flag, quotes).
- [ ] Pydantic model per criterion's facts; one repair attempt on invalid output, then "unclear".
- [ ] Quote locator (D3): exact match, then whitespace-normalized match; no match = grounding failure.

Rules and validation
- [ ] Per-criterion rule functions over extracted facts: thresholds from checklist params, date ordering,
      2-hour event minimum, Type IV channel count, 4% desaturation, symptom/condition list, negation
      and family-history flags. 100% branch coverage (CI gate already in place).
- [ ] Conflicting values across documents → "unclear" (rule, not prompt).
- [ ] Grounding validator wired in: failed quote → "unclear".

Observability and run records
- [ ] Phoenix container; OpenTelemetry spans for retrieval, each extraction (prompt, raw output, parsed
      output, parse errors), grounding, case logic.
- [ ] `RunMetadata` written per run: run ID, git commit, model + digest, prompt version, temperature,
      seed, checklist version, dataset version.
- [ ] Append-only audit log; application logs carry IDs only.

Eval harness
- [ ] Generic `run_eval --system {regex,llm_only,full} --split dev|test [--runs 3]`.
- [ ] Evidence metrics: citation precision (predicted quote overlaps a planted span), evidence recall,
      grounding pass rate.
- [ ] Operational metrics: p50/p95 latency per case, tokens per case, parse-failure rate.
- [ ] Automatic error attribution per mismatch: retrieval miss, evidence miss, extraction error,
      grounding failure, logic error, label error.
- [ ] Baseline (b) LLM-only: one prompt per criterion returning a verdict directly, no retrieval, no
      grounding check.
- [ ] CI smoke set: ~10 dev cases replayed from committed cached responses (CI has no Ollama). Fails
      if headline metrics drop below the committed baseline JSON.

Dataset
- [ ] `cpap-ds-v3` (D2), regenerate and re-freeze; rescore regex baseline on dev.

### Exit criteria
- Dev iteration done; test scored once, 3 runs each for (a), (b), (c), with CIs.
- Error-analysis note per system; D1 targets set and reported against.

### Risks
- **Run time.** 96 test cases × 8 criteria × 3 runs ≈ 2,300 calls per system; at ~5 s per call on a
  laptop that is about 3 hours. The cache makes reruns cheap; plan test runs overnight.
- **7B extraction quality** on dates and negation may be weak. Rules and abstention limit the damage;
  report abstention rate next to accuracy so it cannot hide errors.

---

## Phase 3: Agent and MCP tools

**Goal.** Expose the system as MCP tools and add a LangGraph agent that resolves "unclear" criteria and
writes the reviewer summary, and show by ablation whether the agent helps.

### Tasks
- [ ] Per-case FHIR R4 bundles from the generator (Patient, Condition, DocumentReference), consistent
      with the documents and answer key. Generator change = new dataset version.
- [ ] MCP server with narrow tools and Pydantic arguments: `fhir_lookup(patient_id, resource_type)`,
      `policy_search(query, k)`, `criteria_check(case_id, criterion_id)`. No raw queries or shell.
- [ ] LangGraph agent (D4): runs the pipeline, then for each "unclear" criterion may call tools a bounded
      number of times. It can only change a verdict by calling `criteria_check` with new evidence;
      rules still decide. It never approves or denies.
- [ ] Hard cases where the agent should help: evidence only in the FHIR record, conflicting values
      explained by a later document. Add them as a dataset version, dev and test.
- [ ] Reviewer summary (`prompts/summary/summary-v1.md`): short, cites criterion IDs and quotes.
- [ ] LLM-as-judge for summaries only, calibrated first against owner hand ratings on ~30 summaries;
      report agreement before using it.
- [ ] Case store: reviewer overrides stored with a reason, fed into error analysis.
- [ ] Agent traces in Phoenix (tool calls, steps, stop reason).

### Exit criteria
- Test scored for pipeline vs pipeline + agent (3 runs, CIs). The agent stays only if false-"met" does
  not rise and "unclear" resolution improves.
- Judge calibration result and summary scores reported.

### Risks
- Agents on a 7B model loop or call tools badly. Hard step limit, and the pipeline answer stands if the
  agent fails.

---

## Phase 4: Packaging, infrastructure, CI, demo

**Goal.** One command brings the system up locally; infrastructure is defined in Terraform; evals run in CI.

### Tasks
- [ ] FastAPI service: `POST /cases`, `POST /cases/{id}/check`, `GET /cases/{id}/result`,
      `POST /cases/{id}/overrides`. OpenAPI spec committed (Phase 5 uses it).
- [ ] Docker Compose: app, Ollama (model pulled on first start), Phoenix. One script: `./scripts/up.sh`.
- [ ] Terraform (D5) for the cloud version: container app, storage, secrets placeholders.
      CI runs `fmt`, `validate`, `plan` against a mock backend; no `apply`.
- [ ] CI: unit + contract tests, smoke eval from cache, regression check against committed eval JSON.
      Full eval stays a manual local command.
- [ ] README: results table generated from committed eval JSON only; "Not claimed" list kept.
- [ ] Demo video script and recording (synthetic case, complete vs incomplete, trace walk-through).

### Exit criteria
- Fresh clone → `./scripts/up.sh` → a case checked through the API, on a clean machine.
- CI green; Terraform validates.

---

## Phase 5: Power Apps integration

**Goal.** The existing Power Apps prior-auth app calls the API through a custom connector and shows
criterion-level results with quotes; the reviewer still decides.

### Tasks
- [ ] Connectivity per D6; record it in ADR 012.
- [ ] Custom connector from the Phase 4 OpenAPI spec; definition files committed under
      `power-platform/connector/` (no secrets, no environment bindings).
- [ ] App: "Check documentation" action on a case; new screen with one row per criterion (verdict,
      quote, policy reference) and the case result `documentation complete / incomplete`.
- [ ] Reviewer override with reason, posted back to the API; the existing Dataverse decision history
      remains the record of the human decision.
- [ ] Dataverse: store the AI result summary and run ID on the case, not patient text.
- [ ] Clear labelling in the app: advisory, synthetic data, not a coverage decision.
- [ ] End-to-end test log in `docs/test-results/` like the existing 2026-10-12 results.

### Exit criteria
- Recorded end-to-end run on synthetic cases: complete case, incomplete case, override.

---

## Later
- Service 2: home oxygen (NCD 240.2 + its LCD), new checklist and dataset version.
- Continued CPAP coverage after the 12-week trial (adherence rules), currently excluded.
