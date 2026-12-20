# ADR 006: Arize Phoenix for tracing

**Context.** Each verdict must be debuggable step by step (retrieval, extraction, grounding, logic), locally,
without sending traces anywhere.

**Options considered.** (a) Langfuse, self-hosted. Its
[self-hosting architecture](https://langfuse.com/self-hosting) has a web container and a separate worker
container plus PostgreSQL, ClickHouse, a Redis/Valkey cache and S3-compatible blob storage: heavy beside a
local 7B model on one laptop. (b) Arize Phoenix. Per its
[README](https://github.com/Arize-ai/phoenix), Phoenix is built on OpenTelemetry, ships container images
on Docker Hub, and points to OpenInference for auto-instrumentation. (c) Plain JSON logs: no extra services,
but no trace UI.

**Decision.** Phoenix, run as one container in Docker Compose, with OpenTelemetry/OpenInference spans.
Because instrumentation is OpenTelemetry, switching backends later does not change pipeline code.

**Consequences.** Free and local. Traces may contain synthetic patient text, so they stay on the machine
(treated as PHI). The owner judges Phoenix less common than Langfuse in job postings; that is an
observation, not a measured fact.
