# Model independence: a second model through the second adapter (2026-12-20)

A smoke check, **not a scored evaluation**: the same 5 dev cases (cpap_001, cpap_002, cpap_006,
cpap_012, cpap_013; 149 document-field pairs) run with two models through two different adapters, with no
code change, only a settings file (`run_extraction --settings`). Results files:
[`extraction-smoke-dev-5cases.json`](../../results/medicare-dme-mac-cpap-v1.2/extraction-smoke-dev-5cases.json)
(Qwen) and
[`extraction-smoke-dev-5cases-llama3-openai-compatible.json`](../../results/medicare-dme-mac-cpap-v1.2/extraction-smoke-dev-5cases-llama3-openai-compatible.json)
(Llama 3). Prompt `extract-v1` (tuned for neither model), temperature 0, seed 42.

| | Qwen 2.5 7B, Ollama adapter | Llama 3 8B, OpenAI-style adapter (Ollama `/v1`) |
|---|---|---|
| Correct value | 97 | 98 |
| Correct "not found" | 33 | 28 |
| Miss | 18 | 14 |
| Wrong value (passed every check but wrong) | 1 | 9 |
| Answers rejected by validation | 12: found but empty 6, no quote 4, unparseable 1, item not named in its quote 1 | 55: no quote 30, item not named in its quote 18, quote not on the page 5, found but empty 2 |
| Documents with invalid JSON after repair | 0 | 0 |
| Seconds per model call | 28.3 | 19.8 |

**What it shows.** The pipeline runs unchanged with a different model and a different server interface,
and the run records the provider, model and exact model identity. The validation layer is model
independent too: Llama 3 proposed many findings without a supporting quote, and grounding rejected them
instead of letting them through. On these 5 cases Llama 3 had more wrong values that passed the checks (9
against 1); 5 cases are far too few to compare models, and the prompt was written for neither model.
Choosing a different model for real use would go through change control with a full dev evaluation
(ADR 032).

**Setup notes.** Through the OpenAI-style endpoint, Ollama loaded Llama 3 with a 4,096-token context (the
server's setting, not ours); the largest prompt is about 2,400 tokens, so prompts fit. Llama 3's identity
was recorded as `llama3:latest@365c0bd3…` from the local server's model list.
