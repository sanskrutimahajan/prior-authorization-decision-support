# Azure setup (Phase 1, Task 5)

The Azure OpenAI resources used for the Phase 1 model comparison, and the Azure CLI commands that
created them. They live in a pay-as-you-go subscription, separate from the Azure for Students
subscription (which has no Azure OpenAI quota and is not used here).

Created on 2026-12-26 with Azure CLI 2.94.1. Replace `<subscription>` and `<your-email>` with
your own values; never commit them.

## What exists

| Item | Value |
|---|---|
| Subscription | pay-as-you-go (spending limit off) |
| Resource group | `rg-priorauth-payg`, East US 2, tags `Project=prior-auth`, `env=dev` |
| Budget | `budget-priorauth-payg`, whole subscription, $15/month, email alerts at 50/80/100% of actual cost |
| Azure OpenAI resource | `aoai-priorauth-payg`, kind `OpenAI`, SKU `S0`, East US 2 |
| Deployment `gpt-4.1-mini` | model `gpt-4.1-mini` version `2025-04-14`, **regional Standard** (pay per token), capacity 50 (50K tokens/min), no auto-upgrade |
| Deployment `gpt-4.1` | model `gpt-4.1` version `2025-04-14`, **regional Standard** (pay per token), capacity 50 (50K tokens/min), no auto-upgrade |

**Deployment type.** Both are regional `Standard`: pay per token, no provisioned (reserved)
capacity. Global Standard was planned, but on 2026-12-26 this subscription had 0 Global Standard
quota for `gpt-4.1` in East US 2 (Regional Standard quota: 50 for `gpt-4.1`, 200 for
`gpt-4.1-mini`). Both models use the same type so their latencies are comparable.

**Prices** (Azure Retail Prices API, East US 2, regional, checked 2026-12-26), USD per 1M tokens:

| Model | Input | Output |
|---|---|---|
| gpt-4.1-mini | 0.44 | 1.76 |
| gpt-4.1 | 2.20 | 8.80 |

**Retirement.** Both models are listed as Legacy with a retirement date of 2027-04-14.

## Commands

```bash
SUB="<subscription>"

# 1. Register the resource provider (free; needed once per subscription)
az provider register --namespace Microsoft.CognitiveServices --subscription "$SUB" --wait

# 2. Check quota before creating anything (limits are in units of 1K tokens/min)
az cognitiveservices usage list -l eastus2 --subscription "$SUB" \
  --query "[?name.value=='OpenAI.Standard.gpt4.1' || name.value=='OpenAI.Standard.gpt4.1-mini']"

# 3. Resource group
az group create -n rg-priorauth-payg -l eastus2 --tags Project=prior-auth env=dev \
  --subscription "$SUB"

# 4. Budget on the subscription: $15/month, alerts at 50/80/100% of actual cost
SUBID=$(az account show --subscription "$SUB" --query id -o tsv)
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUBID/providers/Microsoft.Consumption/budgets/budget-priorauth-payg?api-version=2023-05-01" \
  --body '{"properties": {"category": "Cost", "amount": 15, "timeGrain": "Monthly",
    "timePeriod": {"startDate": "2026-12-01T00:00:00Z", "endDate": "2027-12-31T00:00:00Z"},
    "notifications": {
      "actual50":  {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": 50,  "thresholdType": "Actual", "contactEmails": ["<your-email>"]},
      "actual80":  {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": 80,  "thresholdType": "Actual", "contactEmails": ["<your-email>"]},
      "actual100": {"enabled": true, "operator": "GreaterThanOrEqualTo", "threshold": 100, "thresholdType": "Actual", "contactEmails": ["<your-email>"]}}}}'

# 5. Azure OpenAI resource (no charge while idle)
az cognitiveservices account create -n aoai-priorauth-payg -g rg-priorauth-payg -l eastus2 \
  --kind OpenAI --sku S0 --custom-domain aoai-priorauth-payg \
  --tags Project=prior-auth env=dev --subscription "$SUB" --yes

# 6. Two regional Standard deployments (charged per token only). `az cognitiveservices account
#    deployment create` has no option for the version-upgrade policy, so the management API is used.
for MODEL in gpt-4.1-mini gpt-4.1; do
  az rest --method put \
    --url "https://management.azure.com/subscriptions/$SUBID/resourceGroups/rg-priorauth-payg/providers/Microsoft.CognitiveServices/accounts/aoai-priorauth-payg/deployments/$MODEL?api-version=2024-10-01" \
    --body "{\"sku\": {\"name\": \"Standard\", \"capacity\": 50},
      \"properties\": {\"model\": {\"format\": \"OpenAI\", \"name\": \"$MODEL\", \"version\": \"2025-04-14\"},
      \"versionUpgradeOption\": \"NoAutoUpgrade\"}}"
done
```

## Local configuration

The endpoint and key go in `ai-service/.env` (git-ignored); `.env.example` has the variable names
only.

```bash
az cognitiveservices account keys list -n aoai-priorauth-payg -g rg-priorauth-payg \
  --subscription "$SUB" --query key1 -o tsv
```

```text
AZURE_OPENAI_BASE_URL=https://aoai-priorauth-payg.openai.azure.com/openai/v1/
AZURE_OPENAI_API_KEY=<key1>
```

## Running the dev comparison

The deployment and its prices are passed per run, so one `.env` serves both models. Dev split
only, with the call and token caps:

```bash
cd ai-service
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini PRICE_INPUT_PER_MTOK=0.44 PRICE_OUTPUT_PER_MTOK=1.76 \
  uv run python -m evals.run_eval --data evals/datasets/extraction/generated.jsonl --split dev \
  --provider azure --max-calls 250 --max-tokens 500000

AZURE_OPENAI_DEPLOYMENT=gpt-4.1 PRICE_INPUT_PER_MTOK=2.20 PRICE_OUTPUT_PER_MTOK=8.80 \
  uv run python -m evals.run_eval --data evals/datasets/extraction/generated.jsonl --split dev \
  --provider azure --max-calls 250 --max-tokens 500000
```

## Policy search (Phase 2, Task 3)

Added 2026-12-26 for the policy RAG. Same subscription and resource group.

| resource | details | cost |
|---|---|---|
| `srch-priorauth-payg` | Azure AI Search, **Free** tier, **East US** (East US 2 had no capacity for new search services that day: `InsufficientResourcesAvailable`); 50 MB, 3 indexes, one Free service per subscription; semantic ranker on its free plan | $0 |
| `text-embedding-3-small` | deployment on `aoai-priorauth-payg` (East US 2), regional Standard, capacity 50 (50K tokens/min), version 1 (the only version; retires 2028-02-09); upgrade option left at the default `OnceNewDefaultVersionAvailable` | $0.022 per 1M tokens (Azure retail price, regional) |

Regional Standard quota for `text-embedding-3-small` in East US 2 was checked first: limit 350
(thousand tokens/min), 0 used.

```bash
az cognitiveservices usage list --subscription "$SUB" -l eastus2 \
  --query "[?name.value=='OpenAI.Standard.text-embedding-3-small']"
az provider register --subscription "$SUB" -n Microsoft.Search --wait
az search service create --subscription "$SUB" -g rg-priorauth-payg -n srch-priorauth-payg \
  -l eastus --sku free
az search service update --subscription "$SUB" -g rg-priorauth-payg -n srch-priorauth-payg \
  --semantic-search free
az cognitiveservices account deployment create --subscription "$SUB" -g rg-priorauth-payg \
  -n aoai-priorauth-payg --deployment-name text-embedding-3-small \
  --model-name text-embedding-3-small --model-version 1 --model-format OpenAI \
  --sku-name Standard --sku-capacity 50
```

`ai-service/.env` gets `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_API_KEY` (the admin key, written
straight from `az search admin-key show` without printing it), `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`
and `PRICE_EMBEDDING_PER_MTOK=0.022`. A new deployment can answer 404 for a few minutes.

```bash
cd ai-service
uv run python -m app.policy_rag.index build      # first run: 92 chunks embedded, 6,691 tokens, $0.000147
uv run python -m app.policy_rag.index build      # second run: 0 embedded, 0 uploaded, 92 unchanged
uv run python -m app.policy_rag.index search "weeks of physical therapy" --scenario lumbar_esi \
  --payer "Demo Payer D" --as-of 2026-06-30
```

## Dataverse Draft rules (Phase 2, Task 5)

Added 2026-12-29. `app/policy_rag/requirements.py` writes extracted criteria to the app's
Requirements table (`cr36f_priorauthorizationrequirement`) as inactive Drafts. It signs in
app-only (client credentials) as its own application user, so no person's account is used and
its access is limited to one table. Everything below is free: app registrations and application
users need no license.

The Dataverse environment is a Developer environment in a university tenant. The account may be
closed after graduation (risk note in PLAN.md).

**1. App registration** `priorauth-ai-service`, single tenant, with a client secret that expires
after 6 months. The Entra admin center refused app registration for this student account (401),
so the Azure CLI was used, signed in to the university tenant:

```bash
az login --tenant <tenant-domain> --allow-no-subscriptions
az ad app create --display-name priorauth-ai-service --sign-in-audience AzureADMyOrg
az ad sp create --id <app-id>
# the secret goes straight into ai-service/.env, never printed or committed
az ad app credential reset --id <app-id> --display-name ai-service --years 0.5 --query password -o tsv
```

No API permission is added: app-only Dataverse access comes from the application user's
security role, not from `user_impersonation`.

**2. Security role** `AI Criteria Writer` (Power Platform admin center → environment → Settings →
Users + permissions → Security roles), App Opener privileges off:

| table | privileges |
|---|---|
| Prior Authorization Requirement | Create, Read, Write: Organization. Delete, Append, Append To, Assign, Share: None |
| Entity, Entity Key, Attribute, Relationship, Option Set (Customization) | Read: Organization. Dataverse needs all of these to read a table's metadata; the writer checks columns, choices and key before planning |

**3. Application user** for the app id (Settings → Users + permissions → Application users →
New app user), business unit the root, role `AI Criteria Writer` only.

**4. Columns** added to Prior Authorization Requirement (make.powerapps.com → Tables), all
optional, so the app's own rows and forms are unaffected:

| column | type |
|---|---|
| Criterion Key (`cr36f_criterionkey`) | text 100, **alternate key** `Criterion Key` |
| Policy Version (`cr36f_policyversion`) | text 100 |
| Effective Date (`cr36f_effectivedate`) | date only, time-zone independent |
| Source Citation (`cr36f_sourcecitation`) | text (text area format) 4000 |
| Status (`cr36f_status`) | choice: Draft, Active, Retired; no default |
| Duration Unit (`cr36f_durationunit`) | text 100 |
| Qualifier (`cr36f_qualifier`) | text 100 |
| Any Of Group (`cr36f_anyofgroup`) | text 100 |
| Source Run (`cr36f_sourcerun`) | text 100 |

`ai-service/.env` gets `DATAVERSE_URL`, `DATAVERSE_TENANT_ID`, `DATAVERSE_CLIENT_ID` and
`DATAVERSE_CLIENT_SECRET` (placeholders in `.env.example`).

```bash
cd ai-service
# dry run (default): checks the table, prints each row and its action; writes nothing
uv run python -m app.policy_rag.requirements evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_dev.json
# writes the Drafts
uv run python -m app.policy_rag.requirements evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_dev.json --write
```

First write on 2026-12-29: 22 created. Second run: 22 unchanged, nothing written. Creates use POST
for keys that are missing; an upsert by alternate key with `If-None-Match: *` answered 404 in this
environment, so it is not used. Metadata reads needed Read on Entity, Attribute and Relationship
before they worked (Dataverse named each missing privilege in turn); Entity Key and Option Set
were added at the same time.

## Document Intelligence (Phase 3, Task 3)

| resource | details | cost |
|---|---|---|
| `di-priorauth-payg` | Azure AI Document Intelligence, **Free (F0)**, East US, in `rg-priorauth-payg`; created in the portal on 2026-12-30 | $0 (F0: 500 pages a month; only the first 2 pages of a request are analysed; 4 MB files; 1 request per second) |

`/ingest` sends only pages without a text layer, one page per request, so F0's two-page limit
does not cut documents short. Local settings in `ai-service/.env` (from **Keys and Endpoint** in the
portal; the key is never printed or committed):

```bash
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://<resource>.cognitiveservices.azure.com/
AZURE_DOCUMENT_INTELLIGENCE_KEY=<KEY 1>
```

Pages used on 2026-12-30: 10 (the live test's page, then the 9 scanned chart documents once).

## Provenance tables (Phase 3, Task 6)

Two Dataverse tables record each AI run and where every suggested value came from. Free in the
Developer environment. They are new tables with optional columns, so the app is unaffected.

> **PHI.** Evidence Provenance stores the original document text of each quote (mapped back from
> the redacted text by position, never placeholders), and a quote can contain names, dates or
> identifiers. In production both tables hold PHI and need the same access control, retention
> and audit as the case records. In this project all data is synthetic.

| table | rows | columns |
|---|---|---|
| AI Run (`cr36f_airun`) | one per chart run | Run Id (primary name, alternate key), Case (lookup), Endpoint, Prompt Version, Model, Prompt Tokens, Completion Tokens, Cost USD, Latency ms, Run At, Status (OK, Needs manual entry, Failed) |
| Evidence Provenance (`cr36f_evidenceprovenance`) | one per supporting quote | Provenance Key (primary name, alternate key: run id, field, number), Case and AI Run (lookups), Field, Value, Quote (4,000), Document Id, Source File Hash (SHA-256 of the PDF), Page, Line, Approximate, Conflict, Confirmed By (lookup to User), Confirmed At |

Deleting a case or run unlinks its provenance rows (cascade "remove link"); it never deletes them.

**1. Create the tables, inside the app's solution** (`app/provenance_schema.py`, run once by the
owner, signed in as themself; the service's application user cannot change the schema). Every
request names the solution, then the tables (with columns and keys) and the four relationships
are added to it with `AddSolutionComponent`, so a solution export includes them. It refuses a
solution whose publisher prefix is not `cr36f`, skips anything that exists, and publishes at the end.
It asks the Azure CLI for a token from the signed-in account in `DATAVERSE_TENANT_ID`, so a
different default account (for example a personal one) does not matter.

```bash
cd ai-service
az login --tenant <tenant-domain> --allow-no-subscriptions
uv run python -m app.provenance_schema solutions                       # unique names and prefixes
uv run python -m app.provenance_schema plan --solution <unique name>   # prints the steps, changes nothing
uv run python -m app.provenance_schema create --solution <unique name>
```

**2. Role permissions** for the service's application user: add to the `AI Criteria Writer` role
(Power Platform admin center → Environments → the environment → Settings → Users + permissions →
Security roles → AI Criteria Writer), all at Organization level, everything else None:

| table | privileges |
|---|---|
| AI Run | Create, Read, Append, Append To |
| Evidence Provenance | Create, Read, Append |
| Prior Authorization Case | Read, Append To |

No Write or Delete: the service only adds rows and never changes or removes them.

**3. Record a chart** (`app/provenance.py`): ingest the PDFs, extract per document, merge, and
write one AI Run row and one Evidence Provenance row per quote. Dry run by default; model replies
go through the eval cache with a call cap (`--max-calls`, default 0).

```bash
uv run python -m app.provenance --case CA001 --doc progress_note=<pdf> --doc referral=<pdf>          # dry run
uv run python -m app.provenance --case CA001 --doc progress_note=<pdf> --doc referral=<pdf> --write
```

## Tearing down

Deleting the resource group removes the OpenAI resource, its deployments, the search service and the Document Intelligence resource. The Dataverse tables are in the Power Platform environment, not the resource group. The budget is on the
subscription and stays until deleted.

```bash
az group delete -n rg-priorauth-payg --subscription "$SUB"
```
