# ML quality work — December 9, 2026

## What is completed

The original experiment, including its weights and labels, is preserved. A new relevance-only benchmark, review interface, fair comparison pipeline, controlled ablations and guarded release path are implemented. The new benchmark has **no imported human judgments yet**. No new model has been trained on real reviewed supervision, and no new quality gain or expanded-catalog test score is claimed.

| Scope | Original experiment | Expanded application / new protocol |
| --- | --- | --- |
| Catalog | 131 records, 118 exact text groups | 263 eligible records, 229 distinct text opportunities |
| Encoder | Frozen, pinned MiniLM | Same frozen encoder; corpus-compatible vector cache |
| Learned ranker | 97-parameter 6→8→4→1 MLP | Prepared 8-feature linear / small MLP comparison; untrained |
| Actual human review | 24 development pairs: 15 train, 9 validation | 0 imported judgments |
| Final-test labels | AI-authored, incomplete pool | 32 unknown grades, independent reviewer required |
| Website ranking | Original app can use original model | Current app uses TF-IDF, MiniLM and fusion with provisional context rules |

The 24-pair student audit agreed with 21 grades and changed three. Those corrections remain separate: they were not applied to the frozen training data, weights or historical scores. The audit was neither an expert nor fully blinded independent test. Most historical labels are AI-authored; they must not be described as verified ground truth.

## Original five-method validation comparison

All methods use the same original 131-record catalog, ten validation goals in five intent families and 74 judgments. Neither training nor test labels were modified. These models had already been selected with validation data, so this comparison is optimistic development evidence, not a new unbiased experiment.

| Method | nDCG@5 | Precision@5 | Pool-relative Recall@5 | Median latency, ms |
| --- | ---: | ---: | ---: | ---: |
| TF-IDF | .715 | .440 | .520 | .34 |
| Frozen MiniLM | .763 | .520 | .618 | 6.21 |
| Reciprocal rank fusion | .778 | .480 | .557 | 6.58 |
| Linear scorer | .796 | .560 | .652 | 7.96 |
| Small neural ranker | .828 | .580 | .672 | 8.05 |

Latency is warm query encoding and ranking on this laptop, five repetitions after warm-up; it excludes startup, downloads and HTTP. The JSON report includes per-query rankings, p95 latency and family-bootstrap intervals. With only five validation families, correlated goals and incomplete AI labels, score differences do not establish statistical superiority. No additional historical test evaluation was used to choose a model.

Report: `data/v4/reports/original_five_method_validation.json`. Historical held-out test results remain in `docs/training_results.md`; do not mix validation and test numbers.

## Representative development failures

- **User research:** both semantic retrieval and the neural ranker score .613 nDCG@5 for “interview users, evaluate interfaces.” Their first result is COMPSCI 243, *Programming Interview Skills and Practice*. The word “interview” connects different intents. That record is unjudged in this goal's pool, so this is a plausible semantic failure for human inspection, not a newly verified negative. The neural layer did not fix it. Improve intent coverage and review this ambiguity before increasing network capacity.
- **Neural applications:** both methods score .657 for a goal covering vision, language and generative applications. COMPSCI 375 (*Introduction to Natural Language Processing*) and 376 (*Computational Approaches to Human Language*) appear in the top five but have no judgments for this goal. Those catalog titles suggest possible pool omissions. Keep them unknown; the metric's zero credited gain does not establish irrelevance. This is why V4 reports judged coverage and requires actual review.
- **Game development:** neural nDCG .761 versus semantic .710 illustrates that the average result contains per-goal variation. Its top five still include unjudged candidates. This validation example does not justify a general superiority claim or deployment into the expanded corpus.

These observations use saved validation rankings only. They motivate the smaller review protocol and controlled context/feature ablations; no new relevance grades have been assigned from this analysis.

## Review packet: manageable and explicit

Open `output/quality-review/train-review.html`. There are 12 training goals × eight courses = 96 ratings; the first two goals are 16 ratings. Validation has four goals / 32 ratings. A separate reviewer handles the four final-test goals / 32 ratings. This totals 160 judgments, rather than the older V3 proposal's 2,880 relevance judgments plus skill labels.

For each goal, read the catalog title and description and grade relevance: 0 unrelated, 1 weak/supporting, 2 useful, 3 directly useful. Leave uncertain cases unknown. Judge learning relevance independently of whether the student meets prerequisites. No model score or generated suggested grade is displayed. The browser stores a local draft; **Download reviewed JSON** exports the actual submission. Partial imports are supported and retain unknown grades.

Inspect the complete intent-family index before attesting that related goals stay together. Automatic cross-split similarity screening found no flagged pairs, but that does not prove semantic independence. Report related goals rather than approving a questionable split. If grouping must change, version a new benchmark before training; preserve the current packet and any reviews. Do not move a family after inspecting model outcomes.

Candidate pools combine lexical, semantic, fusion and context variants with two random candidates, deduplicated by text opportunity. This reduces duplicate-listing inflation but does not cover the whole catalog. AI-authored scenarios are draft benchmark inputs, not labels or proof of representative student demand.

## Comparison and training design

`config/v4/plan.json` predates review. It fixes the split, seed, minimum supervision, eight features, candidate size, search configurations, early stopping and selection rule. Training requires complete 96-pair / 12-family training and 32-pair / four-family validation reviews, with at least 12 relevant and 12 nonrelevant training pairs. These are minimum engineering gates, not a guarantee that a small dataset can support a reliable neural model.

Goal-only TF-IDF, frozen MiniLM and reciprocal rank fusion are compared with the same candidate exclusions, benchmark and opportunity deduplication. The fixed catalog is deployment knowledge: TF-IDF fits that catalog (transductive information retrieval), not held-out queries or relevance labels. The learned feature scaler fits reviewed training pairs only. MiniLM is never fine-tuned. The linear scorer and MLP use the same eight signals: semantic cosine/rank, TF-IDF cosine/rank, title/description coverage and role/industry similarity. No prerequisite or degree-completion signal is a relevance target.

The small neural model uses AdamW, dropout, weight decay and validation-based early stopping. Checkpoints and hyperparameters use validation only. The selected full-feature MLP is retrained under six fixed ablations: remove career, industry, both, semantic signals, lexical signals or coverage signals. The same selected configuration and seed are reused. Ablations diagnose contributions; they are not extra candidates in an unrestricted winner search. Fusion also has a career × industry four-cell comparison. These ablations are implemented but have not run on human labels.

The release candidate maximizes validation full-catalog nDCG@5, with Precision@5 and a fixed simpler-model order for ties. Report all comparisons, including losses. Test data cannot change that choice.

## Evaluation and uncertainty

Primary metrics rank the full eligible catalog against the reviewed pool. Unjudged results receive no credited gain for these *incomplete-judgment estimates*; they are not saved as negative labels or training targets. Top-five judged coverage is reported so pool omissions remain visible. Secondary pooled reranking metrics condition on the reviewed eight candidates. Recall is relative to relevant items in that pool, never total relevant courses in the catalog. Grades ≥2 count as relevant for precision/recall; nDCG uses graded gain.

Family-level bootstrap intervals and paired nDCG differences against goal-only fusion accompany the new protocol. Four evaluation families give very uncertain intervals. Inspect raw top-five recommendations, grade disagreements, unjudged recommendations and prerequisite statuses before interpreting differences. `ungraded_baseline_diagnostics.json` provides provisional ranking traces and context changes only; it contains no quality scores against unknown labels. A ranking change alone is not an improvement.

Final testing requires an independent complete review, a hashed frozen development benchmark and a sealed validation winner. The first test access reserves a benchmark-global marker, so another run cannot silently reuse it. Do not remove the marker or tune on the reported test. Compatibility checks bind the corpus, pinned encoder weights, taxonomy, feature order and training plan. The selected model may be a simple baseline if the evidence favors it.

## Commands after actual reviews arrive

```sh
python -m src.compass_v2.quality import --path /path/to/downloaded-review.json
python -m src.compass_v2.quality audit
# Only after sufficient complete training and validation review:
python -m src.compass_v2.quality freeze
python -m src.compass_v2.quality train --run-dir models/v4/run-001
# After independent test review, freeze selection before reading test labels:
python -m src.compass_v2.quality seal --run-dir models/v4/run-001
python -m src.compass_v2.quality test --run-dir models/v4/run-001
python -m src.compass_v2.quality activate --run-dir models/v4/run-001
```

Restart the app after activation. The UI then enables **Reviewed selection**, and new profiles default to it. Existing saved search preferences remain explicit. API feature flags distinguish an active baseline from a trained ranker; requesting a neural model cannot silently return a baseline. Academic checks still run separately after relevance ranking. No active V4 release currently exists.

`data/v4/reviews/` and `data/v4/frozen/` are private and ignored by Git. Public packets are ungraded. Deployment files include the V4 plan/model directory; no deployment has been built or published. Keep private reviews out of container build contexts and release archives.

## Verification

The synthetic end-to-end test creates temporary invented labels solely to verify import, freezing, linear/MLP training, ablations, sealed test access, promotion and compatibility rejection. It leaves no real labels or model in the repository. Historical artifact checks protect all 53 frozen files. See `tests/v2/test_quality_protocol.py` and the generated logs in `output/`.
