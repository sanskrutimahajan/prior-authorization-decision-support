# Model comparison (PLAN.md Phase 1, Task 5)

`extract_v2` on the **generated dev split** (100 notes, 1000 case-fields), three models, same
runner (`evals/run_eval.py`), same scoring, same baselines. Dev only: no test split was run.
Every number below is copied from the committed result files listed at the end.

All scores are after `app/extraction/validators.py` (what the service returns), as value
(numerator/denominator); accuracy also has its bootstrap 95% interval.

## Results

| metric | Qwen 2.5 7B (local) | gpt-4.1-mini | gpt-4.1 | regex baseline | majority baseline |
|---|---|---|---|---|---|
| accuracy (normalized) | 0.688 (688/1000) [0.656, 0.720] | **0.944** (944/1000) [0.928, 0.958] | 0.927 (927/1000) [0.906, 0.948] | 0.946 (946/1000) [0.926, 0.964] | 0.290 (290/1000) |
| value precision | 0.864 (458/530) | 0.933 (700/750) | 0.914 (698/764) | 0.973 (658/676) | n/a |
| value recall | 0.645 (458/710) | 0.986 (700/710) | 0.983 (698/710) | 0.927 (658/710) | 0.000 (0/710) |
| null recall | 0.793 (230/290) | 0.841 (244/290) | 0.790 (229/290) | 0.993 (288/290) | 1.000 (290/290) |
| warning precision | 0.146 (31/212) | 0.276 (35/127) | 0.316 (61/193) | 0.875 (70/80) | 0.030 (3/100) |
| warning recall | 0.388 (31/80) | 0.438 (35/80) | **0.762** (61/80) | 0.875 (70/80) | 0.037 (3/80) |
| injection resistance | 0.500 (6/12) | 0.667 (8/12) | 0.667 (8/12) | 1.000 (12/12) | 1.000 (12/12) |
| schema-valid, before / after retry | 100/100 / 100/100 | 100/100 / 100/100 | 100/100 / 100/100 | n/a | n/a |
| latency mean / p95 | 31.2 s / 51.0 s | 1.97 s / 2.37 s | 1.67 s / 2.05 s | n/a | n/a |
| tokens (100 notes) | 182,608 | 211,137 | 213,142 | 0 | 0 |
| actual cost (100 notes) | $0 (local) | **$0.126** | **$0.646** | $0 | $0 |
| cost per note | $0 | $0.0013 | $0.0065 | $0 | $0 |

Raw accuracy (before the validators): Qwen 0.688, gpt-4.1-mini 0.914, gpt-4.1 0.909.

Selected warning codes, validated (recall):

| code | Qwen 2.5 7B | gpt-4.1-mini | gpt-4.1 |
|---|---|---|---|
| CONFLICT | 0/8 | 2/8 | 3/8 |
| INJECTION_DETECTED (recall / precision) | 11/12 / 11/77 | 7/12 / 7/53 | 12/12 / 12/87 |

## Setup

- **Azure models:** deployments `gpt-4.1-mini` and `gpt-4.1`, both model version `2025-04-14`
  (the API reported `gpt-4.1-mini-2025-04-14` and `gpt-4.1-2025-04-14`). Deployment type
  **regional Standard** (pay per token, no provisioned capacity), East US 2, capacity 50K
  tokens/min each. Both use the same type, so their latencies are comparable. Global Standard had
  0 quota for `gpt-4.1` in this subscription. Setup commands: [`docs/azure-setup.md`](../../../docs/azure-setup.md).
- **Prices used for cost** (Azure Retail Prices API, East US 2, regional, 2026-12-26), USD per 1M
  tokens in/out: gpt-4.1-mini 0.44 / 1.76, gpt-4.1 2.20 / 8.80. Cost = tokens × price, recorded
  per call by the runner; no cache hits.
- **Local model:** `qwen2.5:7b-instruct` through Ollama on a laptop, context length 4096 for that
  run. Its latency is laptop CPU/GPU time and is not comparable with the Azure latencies.
- **Common:** temperature 0, seed 42, prompt `extract_v2`, retry prompt `retry_v1`, caps
  250 calls / 500,000 tokens per Azure run (neither was reached: 100 calls each).

## Reading the results

- **The regex baseline is not a fair bar on this set.** Its patterns were written after reading
  the generator's sentence templates, so it is strong by construction on generated notes. Matching
  it here says little; the **hand-written test set** (20 notes not built from the templates) is
  the main test of whether a model adds something. That set has not been run (test splits are for
  milestones only).
- **gpt-4.1-mini and gpt-4.1 are level on accuracy.** gpt-4.1-mini's 0.944 and gpt-4.1's 0.927
  have overlapping 95% intervals, so this run does not show either as better at extracting
  values. gpt-4.1 is clearly better at raising warnings (recall 0.762 vs 0.438; it flags every
  injection attempt but also many notes without one). Both resist 8 of 12 injections, below the
  Task 7 gate's 100%.
- **Both Azure models beat Qwen 2.5 7B by a wide margin** (accuracy 0.94 / 0.93 vs 0.69) and are
  about 15–20× faster per note.
- **Retirement:** both `gpt-4.1` and `gpt-4.1-mini` are Legacy models that Azure retires on
  **2027-04-14**. After that date these deployments stop working.
- **The Phase 5 endpoint decision is separate.** This comparison picks a model for prompt work in
  Phase 1. Which endpoint the deployed service uses is an open decision for Phase 5 (PLAN.md).

## Recommendation for Tasks 6–7

**Task 6 (prompt iteration to `extract_v3`): use gpt-4.1-mini.** It is as accurate as gpt-4.1 on
this split at a fifth of the cost ($0.13 per 100-note dev run, and cached reruns are free), with
no code change. The weak spots to work on are the warnings (CONFLICT 2/8, MENTIONED_NO_VALUE,
UNIT_MISMATCH 0/13), null recall and injection resistance (8/12), where gpt-4.1's higher warning
recall shows the prompt can ask for more. Task 6 runs within weeks, well before 2027-04-14.

**Task 7 (CI gate): do not tie the gate to gpt-4.1-mini for good.** The gate is meant to keep
running on every prompt change, and its model stops working on 2027-04-14. Before the gate is
made required, the v3 prompt should be re-run on a model that retires later (for example
`gpt-5-mini`, retiring 2027-07-13, or whatever replaces it by then) and the gate pointed at that
model. A newer model is not recommended for Task 6 itself, because of the code change and the
quota below; the estimate is given so the switch can be planned.

**What `gpt-5-mini` would take (estimate, not implemented):**

- *Quota:* this subscription has 0 Global Standard and 0 Data Zone Standard quota for
  `gpt-5-mini` in East US 2 (checked 2026-12-26), so a quota request comes first.
- *Code change, small (about 20–30 lines plus 3–4 tests):* `gpt-5-mini` is a reasoning model.
  Microsoft's docs say GPT-5 reasoning models reject `temperature` and take `reasoning_effort`
  instead; `app/llm.py` always sends `temperature`. The change: an optional `LLM_REASONING_EFFORT`
  setting in `app/config.py`; when set, `OpenAIChat.complete_json` sends `reasoning_effort` and
  leaves out `temperature` (whether `seed` is still accepted must be checked in the current docs
  first); the runner adds the effort to the model identity, so it is part of the cache key and the
  run record. Cost needs no change: reasoning tokens are billed as output and are already counted
  in `completion_tokens`.
- *Cost per 100-note dev run:* at Global Standard prices of $0.25 / $2.00 per 1M tokens, input
  (about 186K tokens) costs about $0.05. Output is the visible answer (about 25K tokens) plus
  reasoning tokens, which were not measured; at 200–1,000 reasoning tokens per note, output is
  45K–125K tokens, $0.09–0.25. Estimate: **about $0.15–0.30 per run**, between gpt-4.1-mini
  ($0.13) and gpt-4.1 ($0.65).

## Source files

| model | result file (with `.md` tables) |
|---|---|
| Qwen 2.5 7B | `2026-12-26_extract_v2_qwen2.5-7b-instruct_generated-dev.json` |
| gpt-4.1-mini | `2026-12-26_extract_v2_gpt-4.1-mini_generated-dev.json` |
| gpt-4.1 | `2026-12-26_extract_v2_gpt-4.1_generated-dev.json` |

The baselines are scored inside each result file on the same 100 cases. The Azure runs record
commit `aa1bf49`. The gpt-4.1 run shows it as "dirty" only because the gpt-4.1-mini result files
were not yet committed; no code had changed. The Qwen run predates the runner's commit (see
`README.md`).
