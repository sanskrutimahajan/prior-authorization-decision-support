# ADR 001: Local LLM only, behind a provider-agnostic interface

**Context.** The system reads patient documents. Even with synthetic data, the design should behave as if
the data were PHI, and the project has no budget for hosted inference.

**Options considered.** (a) Hosted API (Claude, GPT): best quality, costs money, data leaves the machine.
(b) Local model via Ollama: free, private, slower and weaker. (c) Hosted open-weights endpoint: cheaper than
(a) but data still leaves the machine.

**Decision.** Qwen 2.5 7B Instruct on Ollama. All calls go through `priorauth.llm.base.LLMProvider`, so a
different provider can be added without touching extraction code. Each run records the Ollama model digest.

**Consequences.** No live hosted demo; slower inference on a laptop; quality ceiling of a 7B model, which
makes the abstention and grounding design (ADR 004, 005) more important. Swapping providers is a config
change plus one adapter class.

## Amendment (2026-11-19, after the real-world review)

*History: an earlier wording let case data live in Dataverse. It was reverted the same day, when the owner
chose the spec's architecture (cases stay in the local PostgreSQL database; see ADRs 021, 025).*

**What changed.** The original context said patient data never leaves the machine. That stops being fully
true once users work cases in Power Apps: the app runs in Microsoft's cloud and reaches the local API
through a custom connector and the on-premises data gateway (ADR 015), so case content shown to users
passes through Microsoft's cloud on its way to their screens.

**Amended decision.** Model inference runs locally. No third-party LLM provider receives patient data:
no hosted LLM API, and no hosted embedding API. Cases, verdicts, evidence and the audit log are stored in
the local PostgreSQL database (ADR 021). Prompts, model inputs, raw model outputs and traces stay on the
local machine (traces stay local, ADR 006).

**Consequences.** Case content does pass through Microsoft's cloud via Power Apps and the gateway. A real
deployment would need that covered by the organization's agreements with Microsoft and by the safeguards
in ADR 013; this project only states that requirement and does not claim it is met.
