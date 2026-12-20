# Data (`cpap-ds-v2`)

All data is synthetic, but it is still handled as PHI (ADR 003).

| Path | Contents | Committed |
|---|---|---|
| `generated/synthea/` | Raw Synthea FHIR R4 bundles (260 adults, aged 30-75) | no (gitignored) |
| `roster-v1.json` | Patients taken from the bundles; criterion confounders removed | yes |
| `cases/<case_id>/` | 3-4 documents (sleep report, office note, problem list, order) + `case.json` | yes |
| `answer_keys/<case_id>.json` | Expected verdict, planting, offsets and hard-case tags per criterion | yes, **evaluator-only** |
| `split-v2.json` | Frozen dev/test case IDs + answer-key hashes (ADR 008) | yes |
| `spotcheck-v2.md` | Hand-review sheet (one dev case per profile) | yes |
| `dataset-manifest.json` | Versions, seed, roster and Synthea jar hashes | yes |

## Design

- 192 cases, 96 dev / 96 test, stratified by profile and formatting. 60 complete, 132 incomplete.
- Each incomplete case changes exactly **one** criterion from a fully documented case (23 profiles), so
  every error maps to one cause. Real requests often have several gaps; that is a known simplification.
- Hard cases per split: negation 8, family history 5, evaluation after test 5, 3% hypopnea rule 5,
  conflicting AHI 5, messy formatting 12.
- AHI/RDI values strictly between 14 and 15 are never generated (gap in NCD B.5 as written).
- Expected case results come from the real rules engine applied to the expected verdicts.

## Labelling decisions

- **No stated diagnosis (profile `p00_no_dx`) → CPAP-00 `unclear`.** The case has a positive sleep test
  and an in-person evaluation, but no document states an OSA diagnosis ("Impression: results forwarded",
  "Suspected OSA"). NCD B.3 can be read as defining the diagnosis as evaluation + positive test, so the
  reviewer decides. Decided 2026-11-19.
- **AHI below 5 (profile `p00_low_ahi`) → CPAP-00 `missing`.** The report states "No obstructive sleep apnea".

## Versions

- `cpap-ds-v2` (gen-1.1, 2026-11-19): `p00_no_dx` relabelled from `missing` to `unclear`. Same seed, so the
  same cases, documents and dev/test assignment as v1; only those six labels (3 dev, 3 test) changed.
- `cpap-ds-v1` (gen-1.0): replaced the same day; never committed, test split never scored.

## Reproduce

```bash
java -jar tools/synthea-with-dependencies.jar -s 20261119 -cs 20261119 -p 260 -a 30-75 \
  --exporter.baseDirectory data/generated/synthea --exporter.fhir.export true \
  --exporter.csv.export false --exporter.hospital.fhir.export false \
  --exporter.practitioner.fhir.export false --exporter.years_of_history 5 \
  --generate.only_alive_patients true Massachusetts
uv run python -m priorauth_datagen.roster
uv run python -m priorauth_datagen.generate      # refuses to overwrite the frozen split
uv run python -m priorauth_datagen.spotcheck --n 23   # writes spotcheck-v2.md
```

Synthea's `master-branch-latest` jar changes over time, so the committed roster, not the jar, is the
reproducible input. The generator is deterministic given the roster and seed.
