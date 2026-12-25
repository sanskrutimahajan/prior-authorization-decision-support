# Prior-auth AI layer: documentation readiness

The goal: a provider-side decision-support tool for hospital authorization staff. For an outpatient order
it would report whether the payer requires prior authorization or only documentation, check the chart
(including scanned outside records) against the payer's written coverage criteria, and show, criterion by
criterion, what the documentation supports, what is missing and what is unclear, each with an exact quote
and its location. It would never approve, deny or submit anything: a person reviews every output, and a
clinician attests the final answers. Most of that is not built yet; the status box below says what is.
Intended use, users and scope:
[docs/deployment/01-intended-use.md](docs/deployment/01-intended-use.md).

It is a general engine for medical-benefit services (equipment, procedures, imaging): each service and
payer is a versioned **policy pack**, and the engine holds no service-specific code. The first pack is
CPAP for obstructive sleep apnea against Medicare's coverage criteria (NCD 240.4); the second is Medicare
facet joint interventions, waiting until its LCD text is traced.

> **Status (Dec 2026).** **Built and tested** (an offline Python package plus evaluation scripts): the CPAP
> pack's policy-traced checklist; synthetic cases with a planted answer key (192 cases, frozen dev/test
> split), rendered as 875 PDFs including scanned faxes; PDF ingestion with OCR; local-LLM extraction of
> fields from each document, where every value must carry a quote found in the page text; a field-level
> evaluator; two regex baselines; the case AND/OR logic. **First result:** on dev, the LLM (prompt v1)
> reaches field F1 0.874 against 0.977 for the regex baseline ([results](#results-so-far)); prompt tuning is
> in progress. **Not built:** per-criterion met / missing / unclear verdicts, the gap list, FHIR input, pack
> selection, the API, worker, database, case app and order-entry check. Those are designed
> ([docs/deployment/](docs/deployment/)) but have no code. All data is synthetic.

## The problem

- Under CMS-0057-F, impacted payers must run a Prior Authorization API from January 1, 2027
  ([CMS fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f)),
  with HL7 Da Vinci CRD, DTR and PAS as the recommended implementation guides.
- For positive airway pressure devices, insufficient documentation accounted for 71.2% of improper payments
  in the 2024 reporting period
  ([CMS compliance tips](https://www.cms.gov/training-education/medicare-learning-networkr-mln/compliance/medicare-provider-compliance-tips/cpap-devices-accessories)).
- Whether a request needs prior authorization depends on the payer. Original Medicare does not require it
  for CPAP (E0601 is not on the
  [DMEPOS Required Prior Authorization List](https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/dmepos/downloads/dmepos_pa_required-prior-authorization-list.pdf),
  updated 2026-07-29), but the documentation must still meet the coverage criteria; Medicare Advantage plans
  must follow the same national and local coverage determinations, using internal criteria only where
  these are not fully established ([CMS-4201-F](https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f));
  facet joint interventions need prior authorization in Original Medicare hospital outpatient departments
  since 2023-07-01
  ([CMS](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services)).

Documentation gaps are found late, by the payer. This tool finds them early, on the provider side, in the
role the [Da Vinci DTR](https://hl7.org/fhir/us/davinci-dtr/) guide describes, adding LLM extraction for
evidence that sits in narrative notes rather than coded data.

## Who uses it

| User | What they get |
|---|---|
| Authorization specialist (primary, usually non-clinical) | Whether auth is needed; per-criterion met / missing / unclear with exact evidence; what to request; a draft package to approve |
| Utilization review nurse | The same view, focused on clinical gaps, requests for more information and denials |
| Ordering clinician | A short list of what is missing and why it matters for coverage; attests the final answers |
| Authorization team lead | Queue status and KPIs (Power Apps dashboard) |
| AI governance committee | Model card, validation report, monitoring plan (planned, ADR 014) |

## Where it fits in the hospital's prior-authorization process

| Step in the hospital | This project |
|---|---|
| 1. Is prior authorization required? (at order entry) | **In scope:** a check at order entry from versioned, sourced payer rules (design, ADR 029) |
| 2. Eligibility (X12 270/271) | Out of scope; coverage is read from the EHR |
| 3. Gather documentation, check it against criteria | **The core:** extraction with citations (built), rule checks and gap list (in progress) |
| 4. Submission (X12 278, PAS, portal, fax) | A draft package for a person to approve; the tool never sends anything (ADR 009) |
| 5. Payer review and decision | Out of scope: provider-side tool |
| 6. Tracking, requests for more information | Case status, deadlines and re-check after new documents (design) |
| 7. Denials and appeals | Out of scope for v1 (appeal drafting only with an evaluation plan) |
| Inpatient admissions, concurrent review | Out of scope for v1 |

Not users: payers, insurer reviewers, patients. No coverage determinations, no clinical advice.

## Architecture (target design)

How it would run in a hospital (design: [docs/deployment/](docs/deployment/), ADRs 029, 030). None of the
components in this diagram exist yet except the local LLM adapter and the policy pack files; the planned
simulated EHR is a HAPI FHIR server with a SMART launch simulator and synthetic patients.

```mermaid
flowchart LR
  subgraph ehr["EHR (simulated)"]
    ORD["Order entry"]
    WQ["Work queue"]
    FS[("FHIR R4 data")]
  end
  subgraph local["Hospital network"]
    CDS["Order-entry check<br/>(lookup, no LLM)"]
    APP["Case app<br/>(SMART launch)"]
    API["API (FastAPI)<br/>authorize · audit"]
    W["Worker<br/>readiness check"]
    PG[("Postgres<br/>cases · audit · jobs")]
    OL["Local LLM<br/>default Qwen 2.5 7B on Ollama"]
    PK["Policy packs"]
  end
  PA["Power Apps<br/>queue + KPI dashboard"]
  ORD -- "order-sign" --> CDS --> PK
  FS -- "new order" --> API
  WQ -- "launch" --> APP --> API --> PG
  W --> PG
  W -- "reads + write-back" --> FS
  W --> OL
  PK --> W
  PA -- "connector + gateway<br/>(read-only)" --> API
```

Each point is marked **built** or **design**.

- **Local inference only, any local model (built).** No third-party LLM provider ever receives patient data (ADR 001).
  The model sits behind a small provider interface: Ollama (default, Qwen 2.5 7B) or any local server with an
  OpenAI-style API, chosen in configuration; addresses outside the local network are refused (ADR 035).
- **Order entry (design):** when an order is signed, a fast rules lookup would answer "prior authorization / documentation
  only / not required" with its source, never blocking signing (ADR 029, 030).
- **Background check, one case per order (design):** the documentation check would run when the order is
  saved, so results are ready when the specialist opens the case, and be written back to the EHR (ADR 030).
- **One entry point (design).** The case app and the Power Apps dashboard would both go through the API,
  which checks the user's role and logs every view, edit and attestation (ADR 013); Power Apps would read
  through a custom connector and the on-premises gateway (ADR 015).
- **Background checks (design).** The API would queue checks in a PostgreSQL job table for a worker, since
  local extraction is slow (ADR 021, 023).
- **Policy packs (layout built, selection design).** Each pack (`packs/<payer>/<jurisdiction>/<service>/<version>/`)
  holds the criteria, policy snapshots, field definitions, prompts and test data. Selecting a pack by
  payer + jurisdiction or plan + service code + date of service is not built; today the scripts take
  `--pack` (ADR 017, 018).
- **FHIR R4 in, FHIR out (design):** patient data would be read from a FHIR server and the output would be
  a draft QuestionnaireResponse plus a gap list (ADR 010, 012). Today the input is the case's PDFs and the
  output is JSON field values.

Details: [docs/architecture.md](docs/architecture.md).

## How a readiness check works (target design)

Built today: step 5 (run on every document of a case, not on retrieved passages), step 6, and the AND/OR
part of step 7. Steps 1-4, the threshold and date checks of step 7, and step 8 are design.

```mermaid
flowchart TD
  A["1 · Select the policy pack<br/>(payer, jurisdiction, service code, date)"] --> B["2 · Fetch FHIR data<br/>minimum necessary per criterion"]
  B --> C{"Coded data<br/>answers it?"}
  C -- yes --> D["3 · Path A: deterministic query"]
  C -- no --> E["4 · Retrieve relevant note passages"]
  E --> F["5 · Path B: LLM extracts facts as JSON<br/>(values, dates, negation, whose)"]
  F --> G["6 · Grounding: quote must exist in the source<br/>else → unclear"]
  D --> H["7 · Python check types: thresholds, dates, AND/OR<br/>→ met / missing / unclear"]
  G --> H
  H --> I["8 · Draft QuestionnaireResponse + gap list<br/>documentation complete / incomplete"]
```

The design choices that matter:
- **The LLM extracts facts; Python decides.** The case AND/OR logic is built and unit-tested with 100%
  branch coverage. Thresholds and date ordering are planned as reusable check types whose parameters a
  pack sets (for CPAP: AHI of 15 or more, at least 2 hours of recording); they are not built yet
  (ADR 004, 019, 028).
- **Abstain rather than guess.** A wrong "met" makes an incomplete case look ready, so ambiguous, conflicting
  or ungrounded evidence becomes "unclear" and goes to a person (ADR 005).
- **Every criterion traces to a policy sentence.** The checklist stores the exact NCD 240.4 sentence for each
  criterion, checked verbatim against a hashed snapshot of the policy text (ADR 002).

## Case workflow

```mermaid
stateDiagram-v2
  [*] --> Checking: specialist creates case
  Checking --> Drafted: worker finishes
  Checking --> CheckFailed: error or timeout
  CheckFailed --> Checking: retry
  Drafted --> Checking: re-check
  Drafted --> NeedsInfo: request documentation
  NeedsInfo --> Checking: re-check
  Drafted --> ReadyForAttestation: specialist sends on
  ReadyForAttestation --> Attested: clinician attests
  Attested --> [*]
```

A re-check never overwrites an answer a person edited; every edit needs a reason; only a clinician can
attest, and the attestation records a SHA-256 hash of what was attested (ADR 012, 013).
Details: [docs/workflow.md](docs/workflow.md).

## Evaluation

- **Synthetic data with a planted answer key.** 192 cases built from [Synthea](https://github.com/synthetichealth/synthea/wiki/HL7-FHIR)
  patients; each case changes one criterion from a fully documented chart, and the answer key records the
  exact character offsets of the planted evidence (ADR 003).
- **Hard cases by design:** negation ("denies daytime sleepiness"), family history mistaken for the
  patient's, evaluation dated after the sleep test, 3% hypopnea scoring rule, conflicting AHI values,
  messy formatting.
- **Scoring rules:** the dev/test split was frozen on 2026-11-19 (date in `split-v2.json`), before the
  extraction code was written; the git history has both in one commit, so it cannot show the order.
  Prompts are tuned on dev only. The test split is scored once per milestone in a single run, after a
  check that 10 test cases give identical outputs when run twice without the cache
  (`run_extraction --no-cache`); bootstrap 95% CIs over cases; every mismatch classified by cause (ADR 008
  and its amendment).
- **Baselines:** (a) keyword/regex (built, at criterion level and at field level); (b) LLM only,
  (c) structured path only and (d) full system are planned.
- **Headline metrics:** for extraction, field precision, recall and F1, and correct "not found". For
  verdicts (once built): false-"met" rate (safety) and recall on "missing" (usefulness).

### Results so far

**Field extraction, dev split** (96 cases, 433 documents; bootstrap 95% CI over cases; answer keys
cpap-ds-v3.1). Test split not run.

| Measure | LLM, prompt v1 | LLM, prompt v1 + approximate quotes on OCR pages | Regex baseline |
|---|---|---|---|
| Precision | 0.972 (0.965–0.979) | 0.972 (0.965–0.979) | 0.998 (0.995–1.000) |
| Recall | 0.795 (0.775–0.812) | 0.805 (0.786–0.822) | 0.958 (0.946–0.969) |
| F1 | 0.874 (0.860–0.886) | 0.881 (0.868–0.892) | 0.977 (0.971–0.983) |
| Evidence quote correct | 0.997 | 0.996 | 0.977 |

The regex baseline wins clearly. The same person wrote the document templates and the regex, so the regex
matches these synthetic documents almost exactly; real documents vary far more. The LLM, Qwen 2.5 7B, has
high precision because every value must be found in its quote and the quote on the page, but it misses
many values: it leaves values empty, skips some fields (channel count, event count, comorbidities) and
converts units itself. It is slightly better at reporting "not found" when evidence is absent and at
quoting. Analysis: [phase4-v1-dev.md](evals/notes/medicare-dme-mac-cpap-v1.2/phase4-v1-dev.md),
[ocr-approximate-grounding-dev.md](evals/notes/medicare-dme-mac-cpap-v1.2/ocr-approximate-grounding-dev.md).
Prompt tuning (at most 4 rounds on a 23-case dev subset) is in progress:
[rounds.md](evals/tuning/medicare-dme-mac-cpap-v1.2/rounds.md). Subset scores are not comparable with the
96-case numbers above.

**Criterion verdicts, regex baseline (a)** on the v1.1 pack, dev split (96 cases, bootstrap 95% CI). No
LLM verdicts exist yet: the verdict step is not built.

| Metric | Value | 95% CI |
|---|---|---|
| False-"met" rate | 0.176 | 0.126 – 0.225 |
| Recall on "missing" | 0.859 | 0.808 – 0.909 |
| Case complete/incomplete accuracy | 0.729 | 0.635 – 0.812 |

It misses every negation, family-history and evaluation-after-test case. Analysis:
[phase1-baseline-dev.md](evals/notes/medicare-dme-mac-cpap-v1.1/phase1-baseline-dev.md).

### Limitations

- **Test measures new cases, not new formats.** One person wrote the document templates, the regex
  baseline and the prompts, and dev and test use the same templates. A test score shows how well the
  system handles new cases in familiar layouts, not unfamiliar documents.
- **Three test answer keys were seen.** While checking the case generator, field answers for test cases
  cpap_007, cpap_009 and cpap_020 were printed. Nothing was tuned on them; they stay in the test split.
- **Tuning used all of dev.** Prompt v2 was written from the error analysis of all 96 dev cases, then tuned
  on a 23-case subset of the same split. Dev scores after tuning are optimistic; only the test run is a
  clean estimate.
- **Synthetic data only.** No real charts, so real-world accuracy is unknown.

## Roadmap

| Stage | Scope | Status |
|---|---|---|
| Policy and data | CPAP checklist traced to NCD 240.4, synthetic cases with planted answer key, 875 PDFs (some scanned), frozen dev/test split | Built (LCD L33718 check and hand spot-check open) |
| Extraction (Stage A) | OCR ingestion, local-LLM extraction with grounded quotes, field evaluator, regex baselines, dev evaluation of prompt v1 | Built |
| | Prompt tuning | In progress |
| | Check types, verdicts, gap list, metric targets, one test-split run | Planned |
| Hospital deployment design | Intended use, workflow and integration, data contracts, safety and governance, security, pilot and rollout ([docs/deployment/](docs/deployment/), ADRs 029-034) | Done (design) |
| Hospital deployment build (Stage B) | Requirement lookup, FHIR data in the simulated EHR, case API and worker, write-back, EHR-launched case app, order-entry check, statuses and deadlines, Power Apps dashboard, structured data and Questionnaire, packaging and governance documents, end-to-end demonstration, rollout playbook | Planned ([plan](docs/plan-extraction-stage.md)) |
| Second pack | Facet joint interventions (Original Medicare hospital outpatient prior authorization) | Waiting for its LCD text to be traced |
| Optional | LangGraph + MCP agent, only if an ablation justifies it (ADR 016) | Optional |

## Repository layout

```
config/settings.yaml        model, OCR, extraction and path settings (config over code)
config/service-terms.txt    terms the CI check bans from engine code (generality rule 5)
packs/<payer>/<jurisdiction>/<service>/<version>/   policy packs (all service-specific content)
  medicare/dme-mac/cpap/v1.2/   current pack
    checklist.json          criteria, each -> exact policy sentence and the fields it reads
    extraction/fields.yaml  the 17 fields to extract, their types, normalisation and validations
    prompts/                extraction prompts, one file per version (extract-v1, v2, v2.1, v2.2)
    policies/               hashed NCD 240.4 snapshot + manifest.json
    dataset/                cpap-ds-v3.1: case PDFs, answer keys, frozen split (see its README)
  medicare/dme-mac/cpap/v1.1/   earlier pack (criteria only, text cases); kept for the criterion baseline
prompts/                    for prompts not tied to a pack (none yet)
src/priorauth/              the engine (no service-specific code)
  schemas/                  Pydantic contracts: policy, fields, evidence, answer key, extraction output
  policy/                   checklist and field loading
  ingest/                   PDF text layer, else Tesseract OCR
  llm/                      provider interface, Ollama and OpenAI-style adapters, response cache
  extraction/               per-document schema and prompt, model call, normalisation, validations
  grounding/                find each quote in its page text (exact, then approximate on OCR pages)
  rules/                    case AND/OR logic (Python, no LLM)
src/priorauth_datagen/      Synthea roster, case and PDF generators, spot-check sheets (harness-only)
src/priorauth_evals/        extraction runs, field evaluator, ingest quality, regex baselines (harness-only)
data/generated/             raw Synthea output (gitignored), shared by packs
tests/unit, tests/contract  correctness of code and committed data
evals/                      results, notes and the tuning log, per pack (separate from tests)
docs/adr/                   ADRs 001-036 (index in docs/adr/README.md)
docs/deployment/            hospital-deployment design, steps 1-6 (no code yet)
docs/architecture.md        components, readiness check, diagrams
docs/workflow.md            case statuses, roles, rules
docs/plan-extraction-stage.md   remaining steps, with decisions
```

## Commands

```bash
uv sync
uv run pytest --cov            # unit + contract tests
uv run ruff check . && uv run mypy
uv run python -m priorauth_evals.run_baseline --split dev --out /tmp/baseline.json   # criterion baseline
uv run python -m priorauth_evals.baselines.regex_fields --pack medicare/dme-mac/cpap/v1.2 --split dev --run-id dev-regex-check
uv run python -m priorauth_evals.field_eval --run runs/dev-regex-check --system regex --out /tmp/fe.json
```

LLM extraction needs Ollama with `qwen2.5:7b-instruct` and Tesseract; one dev run takes about 3 hours on
a laptop: `uv run python -m priorauth_evals.run_extraction --pack medicare/dme-mac/cpap/v1.2 --split dev`.

## Data and privacy

All patients and documents are synthetic (Synthea plus generated notes) and are still handled as PHI:
logs carry IDs, not patient text, and traces stay local. Planned safeguards, all in the API (ADR 013):
role-based access from Entra app roles, an append-only, hash-chained audit log of every view, edit and
attestation, attestation hashes with attested cases locked, and TLS on every connection, including through
the gateway.
A real deployment would also need the organization's own risk analysis, policies and vendor agreements.

## Not claimed

Real patients, real payers or real prior-auth decisions; clinical validation or clinical accuracy;
production deployment or real users; any metric not produced by the eval harness; any component described
above as design.
