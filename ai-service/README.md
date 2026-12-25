# Prior-authorization AI service

FastAPI service being built beside the Power Platform app, task by task, following
[../PLAN.md](../PLAN.md). Built so far (Phase 0, tasks 1-6): project setup, `/health`, the `EvidenceExtraction` schema for
the AI Builder prompt's output, validators that enforce the prompt's rules in code
(`app/extraction/validators.py`), and `POST /extract`: the extraction prompt (in Phase 0 the AI
Builder prompt, unchanged, in `prompts/extract_v1.txt`) sent to Azure OpenAI with strict structured output, then validated; one
retry with the error if the answer is unusable, else `needs_manual_entry`. The four `ai/evaluation` cases
are ported with expected outputs to `evals/datasets/extraction/seed.jsonl` (labels not yet reviewed
by the owner).

Phase 1 so far (task 1): a seeded generator (`evals/generators/extraction.py`) writes 150
synthetic clinic notes (about 1,000-1,700 characters, 9 categories including prompt injections,
distractors, stale copied-forward lines and vague mentions) with labels known by construction to
`evals/datasets/extraction/generated.jsonl`, split 100 dev / 50 test. Warnings are codes
(`CONFLICT`, `UNIT_MISMATCH`, `RANGE_STATED`, `UNSUPPORTED_SCOPE`, `SCOPE_UNDETERMINED`,
`INJECTION_DETECTED`) that
the validators keep consistent with the values. `prompts/extract_v2.txt` is the default prompt
(`extract_v1`, the AI Builder prompt, is kept for the AI Builder replay tests). scopeMatch compares
names after dropping side, spinal level, ICD-10 code, approach, clinical qualifiers and guidance,
against the reviewed synonyms in `config/scopes.toml`. How the data was made, its label balance and an always-majority baseline
(`evals/results/baseline_majority.json`) are in `evals/datasets/extraction/README.md`. No model
has been run on this data yet.

The model is configured through environment variables, or a git-ignored `ai-service/.env` copied
from `.env.example`:
`AZURE_OPENAI_BASE_URL` (`https://<resource>.openai.azure.com/openai/v1/`),
`AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`; optional `PRICE_INPUT_PER_MTOK` and
`PRICE_OUTPUT_PER_MTOK` (USD per million tokens) to report cost. Without them `/extract` answers 503.

```bash
uv sync
uv run uvicorn app.main:app --reload      # http://127.0.0.1:8000/health, docs at /docs
uv run pytest                              # unit tests, no model calls
uv run pytest -m integration               # the 4 seed cases against Azure OpenAI (costs money)
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

CI (`.github/workflows/ai-service-ci.yml`) runs ruff, the format check, mypy and the unit tests on
every pull request that touches `ai-service/`. It needs no secrets.
