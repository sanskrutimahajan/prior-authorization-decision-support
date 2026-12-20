# ADR 016: The LangGraph agent is optional and must earn its place

**Context.** The plan includes a LangGraph agent with MCP tools. The fixed pipeline (structured path,
narrative extraction, Python rules, grounding) may already answer most criteria. An agent adds latency,
nondeterminism and new ways to fail, which a 7B local model makes more likely. Adding it without a
measured reason would be complexity for its own sake.

**Options considered.** (a) Build the system around an agent from the start. (b) Never build an agent.
(c) Build the fixed pipeline and reviewer workflow first; add the agent last as an ablation.

**Decision.** (c). The agent is built only after the reviewer workflow (Phase 3) and packaging (Phase 4),
as optional Phase 6. Its role is limited: look for more evidence on criteria the pipeline left "unclear",
using narrow MCP tools with Pydantic-validated arguments. It cannot set a verdict itself; verdicts still
come from the Python rules on grounded evidence, and it never approves, denies or submits. It runs with a
hard step limit; if it fails, the pipeline's answer stands.

The agent is kept only if, on the test split (3 runs, bootstrap 95% CIs), it lowers the "unclear" rate and
does not raise the false-"met" rate compared with the pipeline alone.

**Consequences.** The agentic part may end as a reported negative result, which is still reported.
The pipeline stays the default path and does not depend on the agent.
