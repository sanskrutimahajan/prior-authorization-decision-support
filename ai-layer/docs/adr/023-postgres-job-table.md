# ADR 023: Background jobs via a PostgreSQL job table

**Context.** Readiness checks run in the worker (ADR 021) because local extraction is slow. Something has
to hand checks from the API to the worker, survive restarts, and record failures.

**Options considered.** (a) Redis + Celery (or a similar queue). (b) A job table in the PostgreSQL database
the system already uses. (c) In-process background tasks in the API.

**Decision.** (b). The API inserts a job row when a case is created or a re-check is requested; the worker
claims jobs from the table so that two workers never take the same job, runs the check, and records
success, failure or timeout. Job rows carry IDs only, never patient text.

**Consequences.** One less service to run and secure. Job state commits in the same transactions as case
updates. Not built for high throughput; a site with large volumes would revisit this.
