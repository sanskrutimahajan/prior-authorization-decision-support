# Retrieval questions

40 questions for the policy search eval (PLAN.md Phase 2, Task 7), in `questions.jsonl`. Each
row has the question, the search filter the criteria extraction would use (scenario, as-of date,
and the payer, or the doc id `cms-L39240` for the CMS LCD), the chunk ids that answer it
(`relevant`, from `app/policy_rag/chunking.py`) and a category: threshold, criterion, or_rule,
known_gap, exclusion, version (Payer D v1 vs v2 by as-of date), admin, cms.

- **Synthetic.** Drafted with Claude Code on 2026-12-29 in its own words; no question shares a
  run of 6 words with any stored policy text (checked by `tests/test_run_retrieval.py`). The
  labels were reviewed and approved by the owner on 2026-12-29 before the split was frozen.
- **Split.** `splits.json`: 22 dev / 18 test, alternating within each category, frozen on
  2026-12-29 with a SHA-256 of each split's questions and labels. Dev only for iteration; the test
  split is run once, against targets committed first (`evals/targets.yaml`, `phase2_retrieval`).
- **Limit.** Every question is filtered to one policy, as criteria extraction searches, so the
  eval measures ranking within a policy (plus the as-of date filter for Payer D), not choosing
  the right policy among several. Policies are short (3 to 34 chunks), which makes this easy.
