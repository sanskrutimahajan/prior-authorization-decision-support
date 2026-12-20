# ADR 034: Pilot and rollout plan, and what this project delivers for it

**Status:** Accepted (owner, 2026-12-20; deployment design step 6,
[`docs/deployment/06-pilot-and-rollout.md`](../deployment/06-pilot-and-rollout.md)). Completes the six-step
deployment design (ADRs 029 to 034).

**Context.** A hospital introduces a decision-support tool in phases, with named owners, trained staff,
a way to keep its rules current, a baseline to judge it against, and a clean way to stop. This project
has no hospital site, real users or real payer responses, so it can deliver the plan and a working
simulation, not a pilot.

**Decision.**
1. **Pilot scope:** sleep medicine, CPAP initial coverage, with Original Medicare (documentation check
   only) and one Medicare Advantage plan requiring prior authorization (synthetic here).
2. **Phases with entry and exit criteria:** readiness (governance, local validation on the site's past
   requests, EHR integration tests, security review, training, downtime rehearsal) → shadow (ADR 032 exit
   criteria) → assisted for a small group → assisted for the whole pilot service line → expansion. Any
   phase steps back when the audited false-"met" rate exceeds its target, a safety-relevant error is
   confirmed, or outages disrupt work. Every new pack or payer passes its own shadow phase.
3. **Roles:** clinical sponsor, operational owner, policy owner, system owner, UR nurse auditors, AI
   governance committee, privacy / security officer, IT / integration.
4. **Policy currency:** the policy owner checks every policy source on a schedule set by the site and
   reviews immediately on announced changes; a change becomes a new pack version through change control
   (ADR 032); old versions remain for dates of service in their effective period (ADR 018).
5. **Baseline:** operational measures (turnaround, touches per case, first-pass approval, denials,
   authorization-related claim denials) are recorded before go-live over at least the length of the
   assisted phase they are compared with.
6. **Switching off:** remove the order-entry hook and launch configuration, revoke the system's EHR
   credentials, stop write-back, keep or delete stored data per the site's retention policy; staff use
   the manual process.
7. **This project's rollout deliverables:** a runnable local end-to-end demonstration on the simulator
   (order, order-entry card, background check, work item, case app, attestation, package, payer response,
   dashboard) with synthetic cases from both payers, and a rollout playbook assembled from the step 6
   document.

**Consequences.**
- Stage B ends with the demonstration and the playbook.
- Site-dependent numbers (weeks, case counts, check interval) stay parameters for the site.
- The project claims no pilot results; operational measures are described, never reported.
