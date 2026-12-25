# Interoperability and hospital deployment

> **Design only, not implemented.** Nothing in this file exists as code, tests or results. It
> records future scope so the ideas are not lost. It is not part of PLAN.md's phases, and
> PLAN.md's stack (Azure, Power Platform, Dataverse) is unchanged by it.

Source: condensed on 2026-12-25 from the archived ai-layer design (tag
`archive/ai-layer-snapshot`: ADRs 009-013, 029-034 and `docs/deployment/01-06`, about 900 lines).
The review that kept only this summary is `docs/migration/ai-layer-inventory.md`.

## Where the system would sit in the standards

HL7 Da Vinci splits prior authorization into three implementation guides: CRD (is prior auth or
documentation needed for this order?), DTR (gather the documentation the payer asks for) and PAS
(submit the request). CMS-0057-F lists CRD, DTR and PAS as recommended implementation guides. This
project's evidence extraction and readiness check would be a provider-side helper in the DTR step:
it finds evidence in the chart and shows what is missing; a person always decides and submits.

## What an EHR integration would need

- **Data model:** FHIR R4 / US Core resources for the patient, the order (ServiceRequest),
  conditions, procedures and documents (DocumentReference), read with SMART on FHIR launch so the
  app opens in the patient and order context.
- **Output:** a draft QuestionnaireResponse for the payer's questionnaire, each answer marking
  whether it came from the AI suggestion or the reviewer, and an attestation by the person who
  submits.
- **Order-entry check:** a fast lookup (no model call) of whether the payer requires prior auth for
  the ordered service, from versioned, dated rules.

## What a hospital would ask before use

- **Intended use and limits:** decision support for staff preparing requests; never an automated
  approval or denial; out of scope for payer-side decisions.
- **Hazards and controls:** wrong "met" (abstain-first design, ADR 002); stale policy (hashed,
  dated snapshots); OCR misreads (approximate quotes flagged, original page shown); wrong patient
  context (launch context must match the case).
- **Change control:** targets before evaluation and regression checks for every change (ADR 004).
- **Rollout:** shadow mode (output hidden, compared with staff work), then assisted mode after an
  audited false-"met" rate within target. In this project the test-split evaluation stands in for
  shadow mode; no real-site step has been performed.
- **Security:** single sign-on identity, role-scoped access, no PHI in this project (synthetic data
  only).
