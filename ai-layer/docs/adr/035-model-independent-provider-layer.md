# ADR 035: Model-independent provider layer, local servers only

**Status:** Accepted (owner, 2026-12-20).

**Context.** The owner asked that the system work with any LLM, not only the default (Qwen 2.5 7B on
Ollama). ADR 001 already put every model call behind `priorauth.llm.base.LLMProvider`, and extraction,
validation, grounding and the rules never name a model server. Three things were still tied to Ollama:
the evaluation runner built the Ollama adapter directly, the settings mixed general and Ollama-only
options, and a model's identity was Ollama's digest. Binding rule 6 still applies: inference is local and
no patient data goes to a third-party model provider.

**Options considered.** (a) Keep Ollama only and make just the model name configurable. (b) Use a
general multi-provider library. (c) Keep the small provider interface, add a factory, and add adapters as
needed, starting with the OpenAI-style chat completions API that many local model servers offer.

**Decision.** (c).
1. **Factory:** `priorauth.llm.factory.make_provider` picks the adapter from `llm.provider` (`ollama` or
   `openai_compatible`); every caller uses it.
2. **Settings:** general options (model, temperature, seed, timeouts, retries, repair attempts, prompt-size
   limit, allowed hosts) are separate from per-provider blocks (`ollama.num_ctx`;
   `openai_compatible.structured_output`, `model_version`, `api_key_env`). Ollama's decoding options, and
   therefore its cache keys, are unchanged.
3. **OpenAI-style adapter:** `structured_output` sends a JSON schema, JSON mode, or the schema inside the
   prompt, depending on what the server supports; in every mode the answer is validated with Pydantic and
   may be repaired once.
4. **Model identity:** each provider supplies an exact identity for run records and cache keys (Ollama:
   its digest; OpenAI-style servers: a required configured `model_version`, for example the weights'
   sha256).
5. **Local only:** the factory refuses a model server address that is not loopback or private, unless the
   host name is listed in `llm.allowed_hosts`.
6. **Isolation check:** a test fails if code outside `priorauth/llm/` (and the settings schema) imports a
   specific adapter or names a model server.

**Why not (b):** a general library brings hosted providers in by default and a large dependency for
three methods' worth of interface; the guard in (5) is simpler to keep honest with our own small
adapters.

**Consequences.**
- Changing the model or server is a configuration change plus, at most, one new adapter; under change
  control (ADR 032) it still needs a regression evaluation, because a prompt tuned on one model may not
  transfer.
- The default stays Qwen 2.5 7B on Ollama (binding rule 6, ADR 001); prompts and results are tuned and
  reported for it.
- Through an OpenAI-style endpoint the server's own context-window setting applies (observed on
  2026-12-20: Ollama loaded Llama 3 with a 4,096-token context through its `/v1` endpoint); the
  prompt-size limit still refuses prompts that would not fit.
- Verified live on 2026-12-20 against the local Ollama server through both adapters (integration tests);
  a 5-case smoke run with a second model (Llama 3) through the OpenAI-style adapter is recorded in
  `evals/results/`.
