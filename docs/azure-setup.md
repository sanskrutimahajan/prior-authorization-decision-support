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

## Tearing down

Deleting the resource group removes the OpenAI resource, its deployments and the search service. The budget is on the
subscription and stays until deleted.

```bash
az group delete -n rg-priorauth-payg --subscription "$SUB"
```
