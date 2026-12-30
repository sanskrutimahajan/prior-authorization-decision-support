# Prior-authorization AI service

FastAPI service being built beside the Power Platform app, task by task, following
[../PLAN.md](../PLAN.md). Built so far (Phase 0, tasks 1-6): project setup, `/health`, the `EvidenceExtraction` schema for
the AI Builder prompt's output, validators that enforce the prompt's rules in code
(`app/extraction/validators.py`), and `POST /extract`: the extraction prompt (in Phase 0 the AI
Builder prompt, unchanged, in `prompts/extract_v1.txt`) sent to the configured model (Azure OpenAI,
or a local model) with strict structured output, then validated; one
retry with the error if the answer is unusable, else `needs_manual_entry`. The four `ai-builder/evaluation` cases
are ported with expected outputs to `evals/datasets/extraction/seed.jsonl` (labels not yet reviewed
by the owner).

Phase 1 so far (task 1): a seeded generator (`evals/generators/extraction.py`) writes 150
synthetic clinic notes (about 1,000-1,700 characters, 9 categories including prompt injections,
distractors, stale copied-forward lines and vague mentions) with labels known by construction to
`evals/datasets/extraction/generated.jsonl`, split 100 dev / 50 test. Warnings are codes
(`CONFLICT`, `UNIT_MISMATCH`, `RANGE_STATED`, `MENTIONED_NO_VALUE`, `UNSUPPORTED_SCOPE`,
`SCOPE_UNDETERMINED`, `INJECTION_DETECTED`) that
the validators keep consistent with the values. `prompts/extract_v3.txt` is the default prompt
(`extract_v2` was the default before Phase 1 Task 6; `extract_v1`, the AI Builder prompt, is kept
for the AI Builder replay tests). scopeMatch compares
names after dropping side, spinal level, ICD-10 code, approach, clinical qualifiers and guidance,
against the reviewed synonyms in `config/scopes.toml`. How the data was made, its label balance and an always-majority baseline
(`evals/results/baseline_majority.json`) are in `evals/datasets/extraction/README.md`. The split
was frozen on 2026-12-25 (`evals/splits.py`: manifest with per-split label hashes, re-freezing
needs `--force`, a test-split run needs `--milestone`; checked by a contract test). The
field-level evaluator (`evals/metrics.py`) scores raw and post-validation answers separately, with
counts and bootstrap intervals for every rate; a majority baseline and a rules-and-regex baseline
are scored on dev (`evals/results/README.md`). A hand-written set (20 notes drafted by Claude from
scenario cards and reviewed by the owner, who verifies every label; reported on its own) has
instructions and a checker in
`evals/datasets/extraction/handwritten/`; all 20 notes are written, reviewed and frozen. The runner (`evals/run_eval.py`) runs one prompt
and model on one dataset split; the first run, `extract_v2` with a local `qwen2.5:7b-instruct`,
is scored on generated dev (`evals/results/`). The test sets have been run once, for milestone
`phase1` (`extract_v3` × `gpt-4.1-mini`, targets committed first): hand-written accuracy 0.925
vs 0.490 for regex, generated test 0.956 vs 0.938 (`evals/results/milestone_phase1.md`).

**Eval gate** (`.github/workflows/eval-gate.yml`, settings in `evals/thresholds.yaml`, check in
`evals/gate.py`): on pull requests that change the extraction prompts (`prompts/extract_*`, `prompts/retry_*`) or `app/extraction/`, the default prompt
runs on generated dev with the gate model (`gpt-4.1-mini`, a paid Azure call of about $0.13,
capped at 250 calls and 500,000 tokens) and is compared with main's committed baseline run. It
fails if validated accuracy drops more than 2 points, if any case lacks a schema-valid answer after
the retry, or if fewer injection cases are resisted than in the baseline. The settings and baseline
come from the base branch. It needs the `AZURE_OPENAI_API_KEY` repository secret and the
`AZURE_OPENAI_BASE_URL` repository variable. After a prompt change is merged, its run becomes the
new baseline: commit the result file and point `baseline` in `thresholds.yaml` at it.

**Document ingestion** (Phase 3, so far local only): `app/ingest/pdf.py` turns a PDF into page
texts, each marked `text_layer` or `ocr`. A page with a text layer of at least 20 non-space
characters uses it; other pages are rendered and read by Tesseract (`app/ingest/tesseract.py`;
install it with `brew install tesseract` on macOS). `ingest_pdf_cached` caches the result by PDF
bytes, ingestion settings and Tesseract version. `app/grounding/locate.py` `ground_quote` finds a
quote in the pages: exact (whitespace-insensitive) first; on OCR pages only, within 10% edits if
the closest place is unique (`OCR_QUOTE_MAX_ERROR_RATE`), flagged `approximate` and returned as the
page's own text. Ported from ai-layer. `POST /ingest` takes a base64 PDF (`doc_id`, `doc_type`, `data`) and
returns its pages; pages without a text layer are read by Azure AI Document Intelligence (layout
model, one page per request; `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT` and `_KEY`, see
`docs/azure-setup.md`) or, with `OCR_BACKEND=tesseract`, locally. Limits: 4 MB and 20 pages per
file. Not yet wired into `/extract`.

**PHI redaction** (`app/redaction.py`): before the model call, `/extract` replaces names, dates of
birth, MRNs, member IDs, phone numbers, emails and SSNs with numbered placeholders (Presidio with
spaCy `en_core_web_lg`, plus custom patterns for the synthetic formats), then puts the values back
in the answer. The mapping stays in memory for the request. `REDACT_PHI=false` turns it off.
Recall and precision on the synthetic charts: `uv run python -m evals.run_redaction --split dev`.

**Charts** (`app/chart.py`): a chart's documents are extracted one by one (redacted, with quotes
placed on pages; near-verbatim quotes on OCR pages snap to the page text, flagged `approximate`)
and merged: agreement keeps every quote, different values give null with a CONFLICT warning
listing each document and page. `uv run python -m evals.run_charts --split dev --estimate`
counts the calls of the PDF eval (per-document PDF path vs the chart pasted as one note). The synthetic PDF charts are in `evals/datasets/charts/README.md`.

**Provenance** (`app/provenance.py`): writes one AI Run row and an Evidence Provenance row per
quote to Dataverse (original-text quote, document, file hash, page, line). Without `--write` it is
a dry run. The tables are created by `app/provenance_schema.py`; see
[`docs/azure-setup.md`](../docs/azure-setup.md).

The model is configured through environment variables, or a git-ignored `ai-service/.env` copied
from `.env.example`. `LLM_PROVIDER` picks one of two:

- `azure` (default; the deployed service and the reported results): `AZURE_OPENAI_BASE_URL`
  (`https://<resource>.openai.azure.com/openai/v1/`), `AZURE_OPENAI_API_KEY`,
  `AZURE_OPENAI_DEPLOYMENT`; optional `PRICE_INPUT_PER_MTOK` and `PRICE_OUTPUT_PER_MTOK` (USD per
  million tokens) to report cost.
- `local` (day-to-day eval work at no token cost): `LOCAL_LLM_MODEL`, for example
  `qwen2.5:7b-instruct` served by [Ollama](https://docs.ollama.com/api/openai-compatibility)
  (`LOCAL_LLM_BASE_URL` defaults to `http://localhost:11434/v1/`). The same client, prompt,
  strict schema and validators are used; cost is reported as null. Set `LLM_TIMEOUT_S=300` on a
  laptop. Ollama's [default context](https://docs.ollama.com/context-length) is 4096 tokens on a
  machine with less than 24 GiB of VRAM, and the OpenAI-compatible endpoint cannot change it. Eval
  runs use 8192, set on the Ollama server: on macOS, `launchctl setenv OLLAMA_CONTEXT_LENGTH 8192`,
  then quit and reopen the Ollama app (`launchctl` settings last until a restart). Check it with
  `ollama ps` (CONTEXT column). The runner records the context Ollama used
  (`run.model.context_length`). The first Qwen dev run used 4096; its largest call was 2,016 tokens.

Every result records which provider and model produced it (`run.provider`, `run.model`). Without
the chosen provider configured, `/extract` answers 503.

```bash
uv sync
uv run uvicorn app.main:app --reload      # http://127.0.0.1:8000/health, docs at /docs
uv run pytest                              # unit tests, no model calls
uv run pytest -m integration               # the 4 seed cases against the configured model
                                           # (Azure costs money; local is free but slow)
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

CI (`.github/workflows/ai-service-ci.yml`) runs ruff, the format check, mypy and the unit tests on
every pull request that touches `ai-service/`. It needs no secrets.

**Readiness** (Phase 2 Task 6, `app/readiness/`): `app_parity.py` is the Power Apps readiness
formula ported as is (Active rules matched on payer, treatment and diagnosis; Met or Missing by
Requirement Name; "X of Y met" with the percentage rounded like `Text(…,"0")`; approval only when
every matched rule is Met), tested on the README examples (6/8 → 75%, 7/8 → 88%, 8/8 → 100%) and
every payer combination in `data/demo-requirements.csv`. `engine.py` scores a policy's criteria
against validated evidence: Met, Missing or Unclear per criterion, any_of_group as OR, qualifiers
passed to the reviewer, units never converted, and a rejected value, a removed value or a field
with CONFLICT, UNIT_MISMATCH, RANGE_STATED or MENTIONED_NO_VALUE never Met. A policy with a known
gap (`policies/criteria.json`) is always `reviewer_check`, because the evidence cannot show whether
the exception applies. Knee MRI criteria read the knee evidence fields (`KneeEvidenceExtraction`);
a knee pain duration rule reads the field in its own unit (weeks or months), and a duration stated
only in the other unit is Unclear, never converted.
`uv run python -m app.readiness.engine --doc-id <policy> --evidence <ValidatedEvidence.json>`.
