# Policy corpus

Coverage policies the policy RAG (PLAN.md Phase 2) retrieves criteria from. Every stored text is
listed in [`manifest.json`](manifest.json) with its source and SHA-256, and a contract test
(`ai-service/tests/test_policy_corpus.py`, also `uv run python -m app.policy_rag.corpus check` in
`ai-service/`) fails if a text no longer matches its hash, if a text is not listed, if a synthetic
policy does not say it is fictional, or if a labelled criterion's quote is not found verbatim in
the section it cites.

## Contents

| folder | what | how it was made |
|---|---|---|
| `cms/` | `L39240.txt`: the "Coverage Indications, Limitations, and/or Medical Necessity" section of CMS LCD L39240, *Epidural Steroid Injections for Pain Management* (contractor Noridian Healthcare Solutions), revision effective 04/16/2026, retrieved 2026-12-26 from the [Medicare Coverage Database](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=39240) | `uv run python -m app.policy_rag.cms_lcd --lcd-id 39240 --out ../policies/cms/L39240.txt` (in `ai-service/`; `app/policy_rag/cms_lcd.py`) |
| `synthetic/` | 5 lumbar epidural steroid injection policies (Demo Payers A–D; Payer D has version 1.0 and 2.0) and 3 knee MRI policies (Demo Payers A–C) | written by hand (drafted with Claude Code); fictional payers |
| `criteria.json` | the criteria of each synthetic policy, labelled by hand: name, type (`boolean` or `min_number`), threshold, unit, section and verbatim quote; criteria sharing an `any_of_group` combine with OR | written by hand alongside the policies |

Only the coverage section of the LCD is stored, converted from the page's HTML to plain text
(headings as `## `, list items as `- ` or `1.`, reference markers as `[5]`). Billing and coding
content, including AMA-licensed CPT code descriptions, is not part of that section and is not
stored. There is no CMS LCD specifically for knee MRI, so the knee MRI scenario uses synthetic
policies only.

## Synthetic policies: what differs on purpose

| policy | physical therapy | symptom duration | imaging | other |
|---|---|---|---|---|
| Demo Payer A, lumbar ESI 1.0 | ≥ 6 weeks | ≥ 3 months | required | medication trial, functional limitation |
| Demo Payer B, lumbar ESI 1.0 | ≥ 4 weeks | ≥ 2 months | not required | specialist evaluation, conservative care failed |
| Demo Payer C, lumbar ESI 1.0 | ≥ 6 weeks **or** a medication trial | ≥ 3 months | required | conservative care failed |
| Demo Payer D, lumbar ESI 1.0 (2025-01-01) | ≥ 4 weeks | ≥ 2 months | not required | functional limitation; superseded by 2.0 |
| Demo Payer D, lumbar ESI 2.0 (2026-07-01) | ≥ 6 weeks | ≥ 2 months | required | functional limitation |
| Demo Payer A, knee MRI 1.0 | ≥ 4 weeks (or home exercise) | ≥ 6 weeks | X-rays within 6 months | exam finding of internal derangement |
| Demo Payer B, knee MRI 1.0 | — | ≥ 3 months | X-rays | conservative care failed, mechanical symptoms |
| Demo Payer C, knee MRI 1.0 | ≥ 6 weeks **or** specialist recommends MRI | ≥ 4 weeks | X-rays | — |

Each synthetic text starts with "FICTIONAL DEMONSTRATION POLICY". The labelled criteria have not
yet had the owner's review; the CMS LCD's criteria are extracted and reviewed in Phase 2, tasks 4
and 7.

## Chunks

`ai-service/app/policy_rag/chunking.py` splits each stored text for retrieval (92 chunks across
the 9 texts; `uv run python -m app.policy_rag.chunking` prints counts and sizes). It splits on
`## ` headings, then makes each numbered item one chunk, with its indented sub-items, `AND`/`OR`
lines, and any list that restarts at a lower number (L39240 Limitations item 13 keeps its own
list 1–4). Text before the first item, such as an "at least one of 4a or 4b" rule, and text after
the list are chunks of their own. A section without a numbered list is grouped by line into chunks
of at most 1,500 characters. Each chunk carries its section path (title, heading, item label), its
exact character offsets in the stored text, and the manifest's fields (payer, policy number,
version, effective date, superseded by). The header lines are not chunked. The texts have no
pages, so `page` is empty.

`text` is exactly the stored text. `embed_text`, the text to embed, is the section path joined
with " › ", then ": ", then `text`, for example
`Demo Payer C: Lumbar Epidural Steroid Injection Coverage › Indications › 4a: 4a. At least 6 weeks…`.

A chunk id comes from the chunk's place in the document, not from a counter, so an edit to one
section leaves the ids of the others unchanged:

| chunk | id |
|---|---|
| numbered item | `demo-payer-c_lesi_v1:indications:4a` (doc id, heading slug, item label) |
| text before the first item | `demo-payer-c_lesi_v1:indications:intro` |
| text after an item | `demo-payer-b_lesi_v1:medical-necessity-criteria:notes` (then `notes-2`, …) |
| unnumbered section | `demo-payer-b_lesi_v1:applicability`; when split, `cms-L39240:definitions-p1`, `-p2`, … |

Tests (`ai-service/tests/test_policy_chunking.py`) check that every body line is in exactly one
chunk, every labelled criterion's quote lies within one chunk of its cited section, `embed_text`
starts with the path and ends with the text, and ids are unique, the same across runs and
unchanged when an unrelated section changes.

## Search index

`ai-service/app/policy_rag/index.py` puts the chunks in Azure AI Search (Free tier; setup in
[docs/azure-setup.md](../docs/azure-setup.md)). Each chunk's `embed_text` is embedded with
text-embedding-3-small and is also the field keyword search reads; `text` is stored for citations
and not searched. A search runs keyword and vector search together, re-ranked by the semantic
ranker, over the policies in force on a given date (effective on or before it, not superseded by
then). The document key is the chunk id in URL-safe Base64, because search keys may not contain
`:`. Each document stores a SHA-256 of `embed_text` and its metadata, so a rebuild embeds and
uploads only changed chunks and deletes removed ones.

Sample searches on 2026-12-26 (top hit shown; retrieval is evaluated in Task 7):

| query | filter | top hit |
|---|---|---|
| how many weeks of physical therapy are required | Demo Payer C | `demo-payer-c_lesi_v1:indications:4a` |
| weeks of physical therapy | Demo Payer D, as of 2026-06-30 | `demo-payer-d_lesi_v1:criteria-for-coverage:1` (4 weeks) |
| weeks of physical therapy | Demo Payer D, as of 2026-07-01 | `demo-payer-d_lesi_v2:criteria-for-coverage:1` (6 weeks) |
| imaging requirement before injection | lumbar ESI | `demo-payer-b_lesi_v1:medical-necessity-criteria:notes` |
| x-rays before knee MRI | knee MRI | `demo-payer-a_knee-mri_v1:coverage-criteria:1` |
| maximum number of injection sessions per year | lumbar ESI | `demo-payer-c_lesi_v1:limitations:1` (then `cms-L39240:limitations:6`) |

## Criteria extraction

`ai-service/app/policy_rag/criteria.py` turns a policy into criteria with citations. Given a payer
("CMS" for the LCD), a scenario, a diagnosis and a date, it picks the one policy in force, retrieves
its 10 most relevant chunks, and asks gpt-4.1-mini (`prompts/criteria_v2.txt`) for criteria: a name
from the scenario's fixed list, a type, a threshold and unit, an optional OR group and qualifier,
the cited chunk and a verbatim quote. Validation drops an entry whose name is not in the list,
whose chunk was not retrieved, whose quote is not in that chunk, or whose threshold is missing or
not in the quote; a qualifier that is not part of the quote is removed. The document, section,
effective date and version come from the cited chunk.

```bash
cd ai-service
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini uv run python -m app.policy_rag.criteria \
  --payer "Demo Payer C" --scenario lumbar_esi --diagnosis "lumbar radiculopathy"
```

Dev results (tuning only; `evals/datasets/criteria/splits.json` holds Payer C knee MRI and Payer D
v1/v2 back for Task 7): `criteria_v2` found all 22 labelled criteria on the five dev policies with
no extras, the right thresholds, citations and OR groups, and 6 of 6 qualifiers
([iterations](../ai-service/evals/results/criteria/criteria_iterations.md)). One CMS L39240 run was
reviewed by hand ([review](../ai-service/evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_cms-L39240.md)):
three criteria and one unmapped requirement kept; validation dropped a 4-week duration the model
had converted to 1 month.

## Retrieval eval

`ai-service/evals/run_retrieval.py` asks 40 labelled questions
(`ai-service/evals/datasets/retrieval/`) through the same hybrid + semantic search, filtered as
criteria extraction filters, and reports recall@5 and MRR@10. Results, nothing tuned between runs:

| split | questions | recall@5 | MRR@10 | cost |
|---|---|---|---|---|
| dev | 22 | 0.985 | 0.970 | $0.000005 |
| test | 18 | 1.000 | 1.000 | $0.000004 |

Test targets were recall@5 ≥ 0.90 and MRR@10 ≥ 0.85 (`ai-service/evals/targets.yaml`); both met.
On dev, Payer C's OR-rule lead-in ranked 6th behind both options, and the over-the-counter
question found the prescription criterion 3rd. Each question is filtered to a single short
policy, so these scores measure ranking within a policy, not choosing among policies
(`ai-service/evals/results/retrieval/`).

## Criteria extraction: test results

Run once on 2026-12-29 (`criteria_v2` × gpt-4.1-mini, $0.0053) on the test split, after the owner
reviewed its labels and with targets committed first (`ai-service/evals/targets.yaml`,
`phase2_criteria`: precision, recall, threshold and citation ≥ 0.90 on the synthetic policies).

| policies | precision | recall | threshold | citation | qualifier captured |
|---|---|---|---|---|---|
| synthetic test (Payer C knee MRI, Payer D v1, v2; 11 criteria) | 1.0 | 1.0 | 1.0 (6/6) | 1.0 | 0/1 |
| CMS L39240 (4 criteria, no target) | 1.0 (3/3) | 0.75 (3/4) | – | 1.0 | 3/3 |

All four targets were met. Payer C's specialist qualifier came back as "orthopedic or sports
medicine", without "specialist", so the strict match counts it as missed. On the CMS LCD the
model again converted "four (4) weeks" to 1 month; validation dropped it (the number is not in
the quote), so the duration is missing rather than wrong. The LCD's rehabilitation-program line was
returned as unmapped. Results: `ai-service/evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_test.md`.

## Labels: qualifiers, notes and known gaps

The labelled criteria of the five dev policies were reviewed by the owner on 2026-12-29. Besides
name, type, threshold, unit, section and quote, a criterion may have:
- `qualifier`: a verbatim part of the quote that narrows what counts and that the type cannot
  express: "for the current episode" and "anti-inflammatory or neuropathic" (Payer A lumbar ESI),
  "spine, pain management or physiatry specialist" (Payer B lumbar ESI), "concordant with the
  symptoms" and "prescription" (Payer C lumbar ESI), "within the last 6 months" (Payer A knee MRI).
- `note`: how an ambiguous line was read (Payer A knee MRI: the 4-week minimum applies to physical
  therapy and to a supervised home exercise program alike; Payer B knee MRI: "symptoms" labelled as
  `kneePainDuration`, in months).

`known_gaps` lists rules the criterion types cannot model, with verbatim quotes: B3 (Payer B lumbar
ESI: imaging is required only with red-flag symptoms) and K3 (Payer A knee MRI: the duration and
therapy requirements are waived after acute trauma or a locked knee). Readiness flags them for a
reviewer (PLAN.md Phase 2, Task 6). The corpus check verifies that every qualifier is part of its
quote and every gap quote is in its cited section.

## Changing a text

Edit the text, then update its `sha256` in `manifest.json` with
`uv run python -m app.policy_rag.corpus hash ../policies/<path>` and fix any criterion whose quote
no longer matches. A changed policy is a new version: add a new file rather than editing an
effective one.
