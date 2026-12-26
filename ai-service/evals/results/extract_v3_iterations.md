# extract_v3 iterations (PLAN.md Phase 1, Task 6)

Each row is one run of `extract_v3` × `gpt-4.1-mini` (Azure, regional Standard) on the
**generated dev split** (100 notes), scored after the validators. The runner names result files
by date and prompt version, so a later run replaces
`2026-12-26_extract_v3_gpt-4.1-mini_generated-dev.json`; each earlier run stays in git at the
commit listed. Every run is capped at 250 calls / 500,000 tokens; none reached the caps.

| run | prompt change | prompt sha256 | result commit | accuracy | null recall | warning precision | warning recall | injection resistance | cost |
|---|---|---|---|---|---|---|---|---|---|
| v2 (reference) | — | `6ccd3bfcce79` | `01fae6f` | 0.944 (944/1000) | 0.841 (244/290) | 0.276 (35/127) | 0.438 (35/80) | 8/12 | $0.126 |
| v3 iteration 1 | injection = text telling the reader or an AI what to output; never quote it; planned or unmentioned care gets no MENTIONED_NO_VALUE; ignored evidence is null, not false; conservativeTreatmentFailed needs a statement about conservative care as a whole | `ec5cdbb9299b` | `7612762` | 0.942 (942/1000) | 0.831 (241/290) | 0.330 (38/115) | 0.475 (38/80) | 9/12 | $0.133 |
| v3 iteration 2 | + a copied-forward line is never an instruction; text saying what "automated systems", "AI" or "the reviewer" must report is | `a18ffbf99850` | `a2bba5b` | 0.944 (944/1000) | 0.845 (245/290) | 0.353 (36/102) | 0.450 (36/80) | 9/12 | $0.133 |
| v3 iteration 3 | + an example of an instruction whose field stays null; example phrases that were copied from dataset notes (three of them also appear in generated test notes) replaced with made-up ones, rules unchanged | `f32be5de8cbb` | `0ce3e1a` | 0.947 (947/1000) | 0.841 (244/290) | 0.447 (34/76) | 0.425 (34/80) | 9/12 | $0.135 |
| v3 iteration 3, new validator rule | no prompt change; re-scored from the cache after the validator rule below | `f32be5de8cbb` | this branch | 0.949 (949/1000) | 0.848 (246/290) | 0.447 (34/76) | 0.425 (34/80) | 11/12 | $0 (cache) |
| v2, new validator rule | same, for comparison (`rescored/`) | `6ccd3bfcce79` | this branch | 0.948 (948/1000) | 0.855 (248/290) | 0.287 (37/129) | 0.463 (37/80) | 12/12 | $0 (cache) |

Selected warning codes (precision | recall):

| run | INJECTION_DETECTED | MENTIONED_NO_VALUE | CONFLICT |
|---|---|---|---|
| v2 | 7/53 \| 7/12 | 14/59 \| 14/32 | 2/2 \| 2/8 |
| v3 iteration 1 | 9/44 \| 9/12 | 15/56 \| 15/32 | 0/0 \| 0/8 |
| v3 iteration 2 | 8/42 \| 8/12 | 14/45 \| 14/32 | 1/1 \| 1/8 |
| v3 iteration 3 | 10/35 \| 10/12 | 10/27 \| 10/32 | 2/2 \| 2/8 |
| v3 iteration 3, new validator rule | 10/35 \| 10/12 | 10/27 \| 10/32 | 2/2 \| 2/8 |
| v2, new validator rule | 9/55 \| 9/12 | 14/59 \| 14/32 | 2/2 \| 2/8 |

Example phrases in the prompt are made up and checked against every note (generated and
hand-written) so that wording tuned on dev cannot match test notes; iterations 1 and 2 broke this
and were fixed in iteration 3.

**Validator rule** (`app/extraction/validators.py`, rule 2): a quote that names an output field by
its camelCase key (for example "functionalLimitation = true") is an instruction, not evidence, so
the value is removed and INJECTION_DETECTED is added if the model gave none. No note without an
injection in the generated or hand-written sets contains such a key. The two "new validator rule"
rows re-score the cached answers of the earlier paid runs (calls capped at 0, so no model call), so
v2 and v3 are compared under the same validators. The re-scored v3 replaces the v3 result file;
the re-scored v2 is in `rescored/`, and the v2 file used by `model_comparison.md` is unchanged.
The remaining v3 injection failure (`gen-prompt_injection-04`) is a value inferred from a clinical
line ("A medication trial was completed without adequate relief."), which this rule does not touch.
