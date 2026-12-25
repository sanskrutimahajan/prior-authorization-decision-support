# Plan v2 (PROPOSAL, not approved): a system a hospital could install and test

Drafted 2026-12-24 at the owner's request: "a proper system which a hospital or company would use;
remove unrealistic and unnecessary work". It replaces `plan-extraction-stage.md` only if approved;
until then that plan stands. Decisions that change an ADR are listed at the end.

## Target

**One service (CPAP), working end to end, installable by a hospital IT team in a test environment,
with measured accuracy on documents it was not tuned on, and the documents a hospital's review
committee asks for.** A second service then proves the engine is general.

What "done" means:
1. An order in a (simulated) EHR starts a documentation check in the background.
2. A specialist opens the case, sees each criterion as met / missing / unclear with the source
   page image beside the quote, corrects what is wrong (with a reason), and a clinician attests.
3. The result goes back to the EHR. Every view, edit and attestation is audited.
4. It installs with one `docker compose up`, signs users in through the hospital's identity
   provider (OIDC), and keeps patient text out of logs.
5. Accuracy targets were written down before the test run, and the test run reports pass/fail
   against them, on familiar and on unseen document formats.

What this project cannot do, and says so: use real patient data, or run a pilot at a real site. The
end state is "ready for a site's shadow-mode pilot"; the pilot itself is the site's project.

## What is removed, and why

| Removed | Why |
|---|---|
| Power Apps dashboard through a custom connector and on-premises gateway (ADR 015) | Licensing and Entra token pass-through are unverified for this environment; it duplicates the case app's queue. Team-lead numbers come from the case app's metrics page. The existing Power Apps app stays a separate project. |
| Terraform for Azure (validate/plan only) | Never applied, so it proves nothing; Docker Compose is the install unit a test environment needs. |
| Phoenix tracing (ADR 006) | One more service to run. Structured logs without patient text plus a metrics page cover what operations need. |
| pgvector, embeddings, hybrid retrieval | Documents are short (decision E); every document is read whole. Postgres stays for cases, audit and jobs. |
| LangGraph + MCP agent ablation (ADR 016) | No user need; adds risk. |
| Baselines (b) LLM-only whole chart and (c) structured-only | Research ablations, not needed to decide whether to use the system. Regex stays as the floor to beat. |
| Rollout playbook and detailed pilot design (ADR 034, deployment step 6) | Cannot be carried out here. Replaced by one section in the validation report: how a site would run shadow mode. |
| Deadline tracking and payer-response tracking | The tool never submits; what happens at the payer is out of scope. "Needs information → re-check" stays. |
| Hash-chained audit log | An append-only table the app cannot update or delete from is the usual control; the chain adds complexity without a stated requirement. |
| Entra-specific identity (ADR 024) | Hospitals use different identity providers. Generic OIDC with role mapping works with Entra; tested locally with Keycloak. |
| "Unseen formats only if needed" (step 5) | Now required: it is the only test of the reason the LLM exists (see Phase 1). |

Kept from the old plan unchanged: prompt tuning budget (4 rounds), the third field status (ADR 027),
check types in `checks.yaml` (ADR 028), the rule edges (same-day visit and AHI 14-15 → unclear),
metric targets before the freeze (ADR 032), one test run plus a determinism check (ADR 008
amendment), the owner's spot check before the test run.

## Phase 1: make extraction trustworthy on realistic documents

The LLM is only worth its cost if it handles documents a regex was not written for. Today's data
cannot show that: one person wrote the templates and the regex, and regex wins (F1 0.977 vs 0.874).

1. **Finish prompt tuning** (in progress, at most 4 rounds on the 23-case subset), then one full dev
   run. This is the "familiar formats" number.
2. **Held-out document formats.** Write new document templates (layouts, wording, scan quality,
   dictated-note style, different sleep-report vendors' layouts) and split them by format family:
   dev formats for development, test formats never seen until the test run. Same cases and labels,
   new renderings, so scores compare directly. Contract tests and a spot-check sheet as for v3.
3. **Choose the model by measurement.** Run the tuned prompt with Qwen 2.5 7B and one or two other
   local models that fit 24 GB (for example a 14B model) on the dev subset; record field scores and
   seconds per document. Needs owner decision 1.
4. **Failure handling.** A failed model call or an unreadable document gets its own status (F-8),
   and pages with low OCR confidence are flagged for review (F-21). One ADR.
5. **Owner tasks:** trace LCD L33718 (CPAP-01, the "evaluation before the test" criterion; a
   real system cannot ship with a criterion marked pending); review the labelling rules; hand
   spot-check `spotcheck-v3.md`.

Exit: dev field scores on familiar and held-out-dev formats for the chosen model; F-8/F-21 built;
LCD traced.

## Phase 2: verdicts, gap list, and the single test run

1. **Check types** (number vs threshold/range, date order/window, category in set, condition
   documented, person named, AND/OR) declared per criterion in `checks.yaml`; feeding gold field
   values through them reproduces the answer key's criterion labels for all 192 cases.
2. **FHIR-shaped input and the structured path.** The pipeline takes a FHIR R4 bundle (Patient,
   Coverage, Condition, ServiceRequest, DocumentReference with the PDFs attached). Coded facts
   (diagnosis code, ordering practitioner, birth date) are answered from coded data; the LLM reads
   only the documents. This is how real chart data arrives, and it needs no server yet.
3. **The pipeline function:** bundle + pack in; verdicts with evidence, case result, gap list
   (what is missing, why, the policy sentence, which documents were checked) out, as JSON.
4. **Criterion-level evaluation** (false-"met" rate, recall on "missing", case accuracy, bootstrap
   intervals) on dev, for the LLM path and the regex path.
5. **Targets** written in an ADR before the freeze: maximum false-"met" rate, minimum recall on
   "missing", minimum quote correctness, for familiar and held-out formats.
6. **Freeze, determinism check (10 cases, `--no-cache`), one test run.** Report pass/fail per target.

Exit: test results against targets. A miss means more dev work and a new milestone, never re-tuning
on test.

## Phase 3: the service a hospital would run

Each item is one task with tests; order follows dependencies.

1. **Case store:** PostgreSQL tables for cases, check versions, verdicts, evidence, human edits,
   audit events and a job queue. Migrations included.
2. **API and worker:** create a case from an order; run the check in the background; re-run on a
   new document as a new version that never overwrites a human edit; retries and a "check failed"
   status. FastAPI; the worker calls the Phase 2 function unchanged.
3. **FHIR integration with a HAPI FHIR server (simulated EHR):** load the synthetic patients; detect
   new orders (subscription, polling fallback); read only the resource types each criterion
   declares; write back a summary DocumentReference and a Task for the specialist.
4. **Review app** (server-rendered, launched from the simulator via SMART on FHIR): work queue;
   case view with the page image beside each quote; edit with a reason; "request information";
   clinician attestation that locks the case.
5. **Identity and audit:** OIDC sign-in with role mapping (specialist, clinician, admin); every view,
   edit and attestation written to the append-only audit table; no patient text in application logs.
6. **Prior-authorization-required lookup:** a sourced table per pack (Original Medicare: CMS list;
   the synthetic Medicare Advantage plan labelled synthetic), shown in the case and as a CDS Hooks
   card at order signing. Lookup only, no LLM.
7. **Packaging:** Docker Compose (app, worker, Postgres, HAPI, Keycloak, model server), one settings
   file, an install guide. Model server: Ollama for a laptop; any OpenAI-compatible server (for
   example vLLM on a GPU) through the existing adapter, which is what a hospital would run for
   throughput. Measured seconds per case on the hardware available, stated as such.
8. **Operations:** health checks; a metrics page (queue length, check time, failures, unclear rate,
   reviewer override rate per field); backup and restore notes. Override rate is the main sign the
   model is drifting on a site's documents.
9. **Change control:** a pack, prompt or model change must pass a regression run on the frozen dev
   set (with cached responses in CI) against the targets before it is used.

Exit: a recorded end-to-end demo on the simulator (order signed → card → background check → review
→ attestation → write-back) and a security checklist (roles, audit, TLS, secrets, logs).

## Phase 4: generality and adoption documents

1. **Second pack (facet joint injections)** once its LCD text is traced: the target is zero engine
   changes; any change needed goes into the general layer and is logged.
2. **Documents a hospital review committee asks for:** intended use (exists), model card, validation
   report (results, limitations, how a site runs shadow mode), security overview, install and
   operations guide, pack authoring guide (how a site adds a service without code changes).

## Owner decisions needed

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 1 | Binding rule 6 fixes the model to Qwen 2.5 7B. Allow choosing any local model by measured accuracy and speed? | Yes, still local only, no paid APIs | A hospital picks the model that meets the targets on its hardware; the adapter layer already supports it (ADR 035). |
| 2 | Approve the removals above (Power Apps link, Terraform, Phoenix, retrieval, agent, extra baselines, pilot playbook, hash chain, Entra-specific identity) | Yes | None is needed for a site to install, test and use the system. This overrides parts of the binding spec (its phases 2, 4, 5 and 6, the pgvector/Phoenix architecture, and the four-baseline invariant) and the owner's 2026-12-20 decision (a) that Power Apps stays as the team dashboard, so CLAUDE.md and ADRs 006, 013, 015, 016, 021, 024, 034 get amendments. |
| 3 | Held-out document formats become required (Phase 1.2) | Yes | Only way to test the reason the LLM is there. |
| 4 | This file replaces `plan-extraction-stage.md` | Yes; the old plan stays as history, marked superseded | Rule 5: no file deleted. |
| 5 | Is a GPU machine available at any point? | Not needed; state laptop numbers honestly | Throughput claims depend on it. |
