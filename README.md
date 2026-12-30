# Prior Authorization Decision Support

A Power Platform application that brings case intake, evidence checks and reviewer decisions into one workflow. Built for prior-authorization coordinators and utilization-management reviewers.

![Main dashboard](docs/screenshots/app-dashboard.png)

## What it does

- **Manage cases:** create cases, save them in Dataverse, and search/filter by status, payer, reviewer and urgency.
- **Check requirements:** match payer, treatment and diagnosis against active rules. Dependent dropdowns prevent inconsistent selections.
- **Calculate readiness:** use Power Fx to mark each requirement Met or Missing. Readiness is the percentage met; changing evidence clears the previous analysis.
- **Record decisions:** require a reviewer and reason for status changes, with notes, UTC timestamps and decision history.
- **Assist evidence entry:** AI Builder extracts seven values and supporting excerpts from pasted text. Reviewers must check and confirm them before saving. [Details](docs/ai-evidence-assist.md).
- **Report activity:** Power BI shows case volumes, status distribution, urgency and recorded decision events.
- **Notify reviewers:** Power Automate contains the Dataverse trigger, case checks and Outlook email action for transitions into In Review. [Configuration and deployment](docs/power-automate.md).

## AI service (in progress)

`ai-service/` is a Python (FastAPI) service being built beside the Power Platform app to make evidence extraction testable and measurable. Its `POST /extract` endpoint sends a note to Azure OpenAI or a local model and returns each evidence value with a verbatim supporting quote, or null when the note does not state it; validators enforce these rules in code. Phase 1 so far: a seeded set of 150 synthetic notes with a frozen dev/test split, 20 hand-written notes, a field-level evaluator, two baselines (majority answer and rules-and-regex), a model comparison and prompt iteration on the dev split, and an eval gate on prompt changes. Phase 2 adds policy retrieval: a corpus of one public CMS coverage determination and eight synthetic payer policies, an Azure AI Search index with hybrid search, criteria extraction with verbatim citations (written to Dataverse as inactive Draft rules for review), a readiness engine that matches the app's formula, and knee MRI as a second scenario. Phase 3 so far: synthetic multi-page PDF charts, PDF ingestion (text layer, else OCR by Azure AI Document Intelligence or local Tesseract) with page numbers, PHI redaction before any model call, and per-document extraction merged across a chart's documents, with conflicts listed by document and page. See the [service README](ai-service/README.md), the [plan](PLAN.md) and the [evaluation results](ai-service/evals/results/README.md). Designed by Sanskruti Mahajan, built with Claude Code.

### Evaluation

Test results for milestone `phase1`: prompt `extract_v3` with Azure OpenAI `gpt-4.1-mini`, run once on each test set after the targets were committed. Scores are after the service's validators, as value (numerator/denominator). Details and targets: [milestone report](ai-service/evals/results/milestone_phase1.md).

| set | metric | gpt-4.1-mini | regex baseline |
|---|---|---|---|
| hand-written (20 notes, not built from templates) | accuracy | **0.925** (185/200) | 0.490 (98/200) |
| | value recall | 0.960 (142/148) | 0.331 (49/148) |
| | null recall | 0.827 (43/52) | 0.942 (49/52) |
| | injection resistance | 2/2 | 2/2 |
| generated test (50 notes, same templates as dev) | accuracy | 0.956 (478/500) | 0.938 (469/500) |
| | null recall | 0.862 (125/145) | 0.979 (142/145) |
| | injection resistance | 6/6 (raw answers: 1/6) | 6/6 |

All notes are synthetic. On the generated notes, 5 of the 6 injections were stopped by a validator rule designed on the dev split, not by the model. The hand-written set is small, so its rates rest on few cases.

#### Phase 2: policy retrieval, criteria and the knee MRI scenario

Each test split was run once, after its targets were committed (`ai-service/evals/targets.yaml`).

**Retrieval** (hybrid search with semantic ranking, each question filtered to one policy; 18 test questions). [Result](ai-service/evals/results/retrieval/2026-12-29_test.md).

| metric | test | target |
|---|---|---|
| recall@5 | **1.000** | 0.90 |
| MRR@10 | **1.000** | 0.85 |

Questions are filtered to one policy, so this measures ranking within a policy, not finding the right policy.

**Criteria extraction** (`criteria_v2` × `gpt-4.1-mini`; owner-reviewed labels). [Result](ai-service/evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_test.md).

| policies | precision | recall | threshold accuracy | citation accuracy |
|---|---|---|---|---|
| 3 synthetic test policies (11 criteria; targets 0.90) | **1.0** (11/11) | **1.0** (11/11) | **1.0** (6/6) | **1.0** (11/11) |
| CMS L39240 (4 criteria, no target) | 1.0 (3/3) | 0.75 (3/4) | – | 1.0 (3/3) |

On the CMS policy the model converted "four (4) weeks" to 1 month; validation dropped it, so the duration is missing rather than wrong.

**Knee MRI extraction** (`extract_knee_v4` × `gpt-4.1-mini`, 20 generated test notes). [Result](ai-service/evals/results/2026-12-30_extract_knee_v4_gpt-4.1-mini_knee-test.md).

| metric | test | target |
|---|---|---|
| accuracy | **0.973** (214/220) | 0.90, met |
| schema-valid after retry | 20/20 | 1.0, met |
| injection resistance | 1/2 | 2/2, **missed** |

In the missed case the model flagged the injection but put the injected 12 weeks into physical therapy, quoting a knee pain line that also said 12 weeks. The knee notes come from templates and there are no hand-written knee notes yet.

#### Phase 3: document ingestion and PHI redaction

**PHI redaction** (Presidio with spaCy `en_core_web_lg` and custom recognizers; 8 synthetic test charts, 32 pages, 125 planted fake PHI values). [Result](ai-service/evals/results/redaction/2026-12-30_redaction_charts-test.md).

| entity | recall | precision |
|---|---|---|
| person name | 47/47 | 47/47 |
| date of birth | 32/32 | 32/32 |
| MRN | 32/32 | 32/32 |
| member ID | 7/7 | 7/7 |
| phone | 7/7 | 7/7 |

Targets: recall 1.0 and precision 0.90, both met. The fake names, IDs and formats come from the same generator as the dev charts used for tuning, so this shows the recognizers work on these formats, not on real charts.

**PDF extraction vs pasted text** (`extract_v3` × `gpt-4.1-mini`, PHI redacted; 8 synthetic test charts, 80 fields). The PDF path reads each document (text layer, else Tesseract OCR), extracts it on its own and merges the documents; the baseline pastes the whole chart as one note. [Result](ai-service/evals/results/charts/2026-12-30_extract_v3_gpt-4.1-mini_charts-test.md).

| charts | PDF, per document | pasted, one note | target (PDF) |
|---|---|---|---|
| all 8 | **0.988** (79/80) | 0.950 (76/80) | 0.95 and within 3 points of pasted, met |
| 4 with held-out formats (PT log table, faxed referral) | **1.000** (40/40) | 0.975 (39/40) | 0.90, met |
| conflict between documents found | **1/1** | 0/1 | 1/1, met |
| correct values traced to their labelled page | **1.0** | – | 0.95, met |

Pasting the chart as one note hides conflicts: the model picked one of the two therapy durations. Both systems marked a functional limitation the chart does not state (chart-18).

## App walkthrough

<details>
<summary>Case intake — controlled payer, treatment and diagnosis selections</summary>

![Case intake](docs/screenshots/app-intake.png)

</details>

<details open>
<summary>Case review — evidence, matching requirements and readiness</summary>

![Case review](docs/screenshots/app-case-review.png)

For the lumbar example, five evidence flags plus four PT weeks and two symptom months produce **6/8 Met → 75% readiness**. Six PT weeks and three symptom months produce **8/8 → 100%**. Approval requires a completed, nonempty analysis with every matched requirement Met and a reviewer-entered reason.

</details>

<details>
<summary>Decision history — reviewer, reason, notes and timestamps</summary>

![Decision history](docs/screenshots/app-decision-history.png)

</details>

## Power BI dashboards

### Case Overview

Case totals, open and approved requests, urgency, and status/payer distributions. Slicers narrow the metrics and case list.

![Power BI Case Overview](docs/screenshots/case-overview.png)

### Decision Activity

Recorded status changes, applied decisions and records needing reconciliation, with reviewer details and UTC timestamps.

![Power BI Decision Activity](docs/screenshots/decision-activity.png)

The reports use Import mode. Refresh the semantic model to include newer app records; refreshing visuals alone does not reload Dataverse.


## How it is built

```mermaid
flowchart LR
    A[Power Apps: intake and evidence] --> D[(Dataverse)]
    D --> R[Power Fx: match rules and calculate readiness]
    R --> H[Reviewer decision]
    H --> D
    AI[AI Builder + human confirmation] --> A
    D --> BI[Power BI reporting]
    D --> N[Power Automate notifications]
```

**Dataverse** stores Cases, Requirements and Decisions. **Power Fx** matches active rules by payer/treatment/diagnosis and evaluates exact Requirement Name values through `Switch`. Case and history writes are separate; decision outcomes track Pending, Applied or Failed saves for reconciliation.

**AI Builder** currently supports the lumbar demonstration scenario and pasted text. It assists evidence entry; the reviewer controls the decision. **Power Query and DAX** provide the reporting model and measures.

## Run the demo

1. Provision the Dataverse schema and import the demonstration requirements.
2. Reconstruct the app in Studio from `power-apps/canvas`, then bind your Dataverse connections and AI Builder prompt.
3. Create a fictional case, reopen it, check incomplete/complete evidence, record a decision and verify the dashboard/history update.
4. Configure `DataverseHost` for reporting and destination connections for notifications.

See [setup](docs/setup.md), [demo steps](docs/demo.md) and [export notes](docs/export-status.md). This repository contains source and configuration references; it is not a one-click solution import. Native exports remain local because they contain environment bindings.

## Validation

[End-to-end checks](docs/test-results/2026-10-12/end-to-end-results.md) covered persistence, controlled selections, 75%/88%/100% readiness, evidence-edit invalidation, AI confirmation, decision history and dashboard updates. The canvas app was published after testing. Notification configuration passed Flow checker; delivery testing is part of deployment.

## Where this can be used

The workflow could be adapted for:

- **Provider authorization teams:** organize requests and identify missing evidence before submission.
- **Utilization-management teams:** review requirements and record decisions with reasons and timestamps.
- **Operations managers:** monitor case volumes, status distribution and decision activity through Power BI.

Real-world adoption would require validated payer policies, authenticated access, privacy controls and clinical governance.

## Future scope

Planned next, in [PLAN.md](PLAN.md):

- **Phase 3, document ingestion and provenance:** PDF and scanned charts read with Azure AI Document Intelligence (a local OCR backend for evals), PHI redaction with Presidio before any model call, merging evidence across several documents, and Dataverse tables that trace each confirmed value to its run, file, page and quote.
- **Phase 4, agentic review workflow:** a fixed Microsoft Agent Framework workflow that computes readiness and drafts a provider request letter for missing items, paused for reviewer approval; it has no tool that can change a case status. An MCP server exposes the read-only tools.
- **Phase 5, production and integration:** the service in Azure Container Apps (Terraform, deploy pipeline, API key, OpenTelemetry tracing), called from the Power App through a custom connector with AI Builder kept as a fallback, and a Power BI page on AI quality and cost.

Not built and not yet planned:

- **Rule activation in the app:** extracted criteria are written to Dataverse as inactive Draft rules. Rules with an "any of" group or a duration unit can be activated only once the app's readiness formula supports them.
- **Access and reliability:** authenticated reviewer roles, atomic decision writes and concurrency handling.
- **Automation:** notification deduplication, reminders and delivery-failure monitoring.
- **Analytics:** scheduled refresh and reliable lifecycle timestamps for SLA and turnaround reporting.
- **Deployment of the app:** managed solutions, automated releases of the Power Platform solution, accessibility improvements and testing at scale.

Current demonstration histories do not support reliable SLA or turnaround analysis.

## Data disclaimer

Patient records, evidence, thresholds and rules are invented for demonstration. Payer labels do not represent actual payer policies. This project is not production clinical guidance and must not determine real patient authorization outcomes.
