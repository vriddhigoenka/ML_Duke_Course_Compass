# ML and attribution audit — December 9, 2026

The original trained experiment reproduces. The expanded app currently uses
frozen semantic retrieval and TF-IDF; its new supervised models remain untrained.

## Checks completed

| Check | Result |
| --- | --- |
| Repeat all three original configurations using only train/validation data | Complete selected summaries match exactly |
| Reproduce selected 6 → 8 → 4 → 1 network | Same 97 parameters, epoch 65 and validation nDCG@5 of 0.827758 |
| Compare exported parameters and scaler | Maximum array difference 0.0 |
| Recompute saved Precision@5, Recall@5 and nDCG@5 | All 60 original retrieval and 80 original neural per-query rows match |
| Training, inference and product regression tests | 57 passed (31 current, 26 original) |
| Frozen original files | All 53 hashes unchanged |
| Dependency consistency | `pip check` passed |
| AI attribution | Documentation plus file-level comments in source/tests |

The isolated training repetition writes under ignored `output/ml-audit/` and
never replaces the selected original model. Metrics were recomputed from saved
rankings; no new held-out test inference or test-driven tuning was performed.
Machine-readable checks are in `data/v3/reports/ml_audit.json`.

## Corrections made

- Out-of-fold skill predictions now propagate across every exact-text course
  alias. Previously an alias could retain a full-fit prediction even when its
  canonical listing was held out. This affected the prepared, untrained pipeline.
- Skill feature bundles now bind skill IDs, column order and vocabulary/pattern
  checksums, preventing changed definitions from silently reinterpreting predictions.
- Selection sealing rejects changed training plans, non-finite validation results,
  missing development hashes and choices differing from the validation winner.
- Promotion rejects a final report from a different selection seal and requires
  the pinned encoder. Empty learned-mode candidate pools return no results.
- Model information and score labels distinguish baseline ordering from learned
  relevance logits. Neither is a calibrated student-success probability.
- Missing attribution headers, stale document scopes, the README Evaluation
  section and the local self-assessment were corrected.

## What the results mean

Precision@5 counts labeled grades of at least 2 among five suggestions. Recall@5
is relative to the incomplete judged pool. nDCG@5 rewards ranking higher grades
near the top; 0.810 nDCG is not 81% accuracy. Unjudged courses receive zero gain
for these metrics but are not silently used as negative training examples.
The TF-IDF vocabulary uses the fixed catalog; the evaluation concerns new goals
within that catalog, not generalization to unseen university catalogs.

The original benchmark ranks 131 catalog record IDs, including 118 distinct
exact title/description groups. Its metrics count records, so overlapping
listings can occupy separate positions. The expanded app groups exact-text
opportunities for display; its ranking units and any future scores are different.
This is another reason not to compare original and expanded results directly.

The neural model was trained separately; MiniLM was not fine-tuned. Its selected
configuration has no dropout or weight decay; other tested configurations used
them. Saving feedback does not perform online learning. Topic labels and
core/supporting tiers in the current app are fixed catalog/ranking heuristics.
The pathway is a rule graph, not a learned planning or reinforcement-learning model.

## Attribution and remaining limits

The supplied handout, page 5, requires attribution in **ATTRIBUTION.md** and
**function/class/file comments**, according to the extent of generation. Both
locations are present. The account preserves the student's reported initial
work and identifies generated/revised code, AI labels, debugging and validation.
Responsibility and technical understanding still belong to the submitter.

Original labels were AI-authored and non-expert. The later student audit covered
24 development pairs (21 agreements, three changes), was not fully blinded,
and did not change the frozen labels or results. Older model metadata saying
“human audit pending” is a training-time snapshot; `docs/label_audit.md` records
the subsequent audit. Reproducible arithmetic cannot establish expert relevance.

The expanded 240-goal benchmark is ungraded; its skill/ranking models and final
evaluation remain gated on real review. There are no new model-quality scores,
calibrated uncertainty, PCA/clustering, encoder fine-tuning, generative RAG or RL
results to claim. Code tests do not establish improved student outcomes.

Videos, direct video links and Gradescope submission remain pending. In the
technical walkthrough, distinguish the original trained ranker from the current
retrieval app and explain grouped splits, train-only scaling, loss/backpropagation,
validation selection and incomplete-label evaluation in your own words.
